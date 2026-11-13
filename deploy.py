"""
Complete Automated Deployment Script for Resume Builder Microservice.
Deploys FastAPI + Typst microservice to AWS Lambda (Container Image) with a public Function URL.
"""

import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ENV_FILE = ROOT_DIR / ".env"


def print_step(title: str):
    print(f"\n{'='*70}\n>> {title}\n{'='*70}")


def run_cmd(cmd: list[str], check: bool = True, capture_output: bool = True, env: dict = None) -> subprocess.CompletedProcess:
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    
    cmd_str = " ".join(cmd)
    res = subprocess.run(cmd, capture_output=capture_output, text=True, env=proc_env)
    if check and res.returncode != 0:
        print(f"[ERROR] Command failed: {cmd_str}")
        if res.stderr:
            print(f"[STDERR]: {res.stderr}")
        if res.stdout:
            print(f"[STDOUT]: {res.stdout}")
        sys.exit(res.returncode)
    return res


def load_env_file() -> dict[str, str]:
    env_vars = {}
    if not ENV_FILE.exists():
        print(f"[WARN] No .env file found at {ENV_FILE}. Using process environment variables.")
        return env_vars
    
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                env_vars[key] = val
    return env_vars


def package_source_zip(zip_path: Path):
    print_step(f"Packaging Source Code into {zip_path.name}")
    ignored_dirs = {"venv", ".venv", ".git", ".pytest_cache", "__pycache__", "scratch", ".idea", ".vscode"}
    ignored_files = {"source.zip", ".env", "lambda-env.json", "cors.json"}
    ignored_extensions = {".pyc", ".pdf"}

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(ROOT_DIR):
            dirs[:] = [d for d in dirs if d not in ignored_dirs]
            rel_root = Path(root).relative_to(ROOT_DIR)
            
            if rel_root != Path("."):
                dir_entry = rel_root.as_posix() + "/"
                z.writestr(dir_entry, "")

            for f in files:
                if f in ignored_files or any(f.endswith(ext) for ext in ignored_extensions):
                    continue
                file_path = Path(root) / f
                arcname = (rel_root / f).as_posix()
                z.write(file_path, arcname)

    size_kb = zip_path.stat().st_size / 1024
    print(f"Archive created: {zip_path.name} ({size_kb:.1f} KB)")


def main():
    print_step("Resume Builder Microservice - AWS Deployment")
    
    # 1. Parse .env
    env_file_data = load_env_file()
    
    # Check if user defined AWS credentials in .env
    aws_access_key = env_file_data.get("AWS_ACCESS_KEY_ID") or os.environ.get("AWS_ACCESS_KEY_ID")
    aws_secret_key = env_file_data.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("AWS_SECRET_ACCESS_KEY")
    aws_session_token = env_file_data.get("AWS_SESSION_TOKEN") or os.environ.get("AWS_SESSION_TOKEN")
    aws_region = env_file_data.get("AWS_REGION") or env_file_data.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "ap-southeast-2"

    cli_env = {}
    if aws_access_key and aws_secret_key:
        print("[INFO] Using AWS credentials loaded from .env")
        cli_env["AWS_ACCESS_KEY_ID"] = aws_access_key
        cli_env["AWS_SECRET_ACCESS_KEY"] = aws_secret_key
        if aws_session_token:
            cli_env["AWS_SESSION_TOKEN"] = aws_session_token
    cli_env["AWS_DEFAULT_REGION"] = aws_region
    cli_env["AWS_REGION"] = aws_region

    # 2. Check AWS Identity
    print_step("Verifying AWS Caller Identity")
    id_res = run_cmd(["aws", "sts", "get-caller-identity", "--region", aws_region], env=cli_env)
    caller_id = json.loads(id_res.stdout)
    account_id = caller_id["Account"]
    caller_arn = caller_id["Arn"]
    print(f"Account ID:  {account_id}")
    print(f"Caller ARN:  {caller_arn}")
    print(f"Target Region: {aws_region}")

    # 3. Target Resource Names
    ecr_repo_name = "resume-builder"
    ecr_uri = f"{account_id}.dkr.ecr.{aws_region}.amazonaws.com/{ecr_repo_name}"
    image_tag = "latest"
    full_image_uri = f"{ecr_uri}:{image_tag}"
    s3_bucket = f"channelhire-build-{account_id}"
    codebuild_role_name = "codebuild-resume-builder-role"
    codebuild_project_name = "resume-builder-build"
    lambda_role_name = "resume-builder-lambda-role"
    lambda_func_name = "resume-builder-service"
    zip_path = ROOT_DIR / "source.zip"

    # 4. Ensure ECR Repo
    print_step("Ensuring Amazon ECR Repository")
    ecr_check = run_cmd(["aws", "ecr", "describe-repositories", "--repository-names", ecr_repo_name, "--region", aws_region], check=False, env=cli_env)
    if ecr_check.returncode != 0:
        print(f"Creating ECR repository: {ecr_repo_name}")
        run_cmd(["aws", "ecr", "create-repository", "--repository-name", ecr_repo_name, "--region", aws_region], env=cli_env)
    else:
        print(f"ECR repository exists: {ecr_uri}")

    # 5. Ensure S3 Bucket
    print_step("Ensuring S3 Source Bucket")
    s3_check = run_cmd(["aws", "s3api", "head-bucket", "--bucket", s3_bucket, "--region", aws_region], check=False, env=cli_env)
    if s3_check.returncode != 0:
        print(f"Creating S3 bucket: {s3_bucket}")
        create_args = ["aws", "s3api", "create-bucket", "--bucket", s3_bucket, "--region", aws_region]
        if aws_region != "us-east-1":
            create_args.extend(["--create-bucket-configuration", f"LocationConstraint={aws_region}"])
        run_cmd(create_args, env=cli_env)
    else:
        print(f"S3 bucket exists: {s3_bucket}")

    # 6. Ensure CodeBuild Role
    print_step("Ensuring CodeBuild Service Role")
    role_check = run_cmd(["aws", "iam", "get-role", "--role-name", codebuild_role_name], check=False, env=cli_env)
    if role_check.returncode != 0:
        print(f"Creating IAM role: {codebuild_role_name}")
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [{"Effect": "Allow", "Principal": {"Service": "codebuild.amazonaws.com"}, "Action": "sts:AssumeRole"}]
        }
        trust_file = ROOT_DIR / "_temp_cb_trust.json"
        with open(trust_file, "w") as f:
            json.dump(trust_policy, f)
        run_cmd(["aws", "iam", "create-role", "--role-name", codebuild_role_name, "--assume-role-policy-document", f"file://{trust_file}"], env=cli_env)
        trust_file.unlink(missing_ok=True)

        for policy_arn in [
            "arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser",
            "arn:aws:iam::aws:policy/CloudWatchLogsFullAccess",
            "arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess"
        ]:
            run_cmd(["aws", "iam", "attach-role-policy", "--role-name", codebuild_role_name, "--policy-arn", policy_arn], env=cli_env)
        time.sleep(10)
    else:
        print(f"CodeBuild IAM role exists: {codebuild_role_name}")

    # 7. Package and Upload Source
    package_source_zip(zip_path)
    print_step("Uploading Source Archive to S3")
    run_cmd(["aws", "s3", "cp", str(zip_path), f"s3://{s3_bucket}/source.zip", "--region", aws_region], env=cli_env)
    zip_path.unlink(missing_ok=True)

    # 8. Ensure CodeBuild Project
    print_step("Ensuring CodeBuild Project")
    cb_check = run_cmd(["aws", "codebuild", "batch-get-projects", "--names", codebuild_project_name, "--region", aws_region], env=cli_env)
    cb_data = json.loads(cb_check.stdout)
    if not cb_data.get("projects"):
        print(f"Creating CodeBuild project: {codebuild_project_name}")
        run_cmd([
            "aws", "codebuild", "create-project",
            "--name", codebuild_project_name,
            "--source", f"type=S3,location={s3_bucket}/source.zip",
            "--artifacts", "type=NO_ARTIFACTS",
            "--environment", "type=LINUX_CONTAINER,image=aws/codebuild/standard:7.0,computeType=BUILD_GENERAL1_SMALL,privilegedMode=true",
            "--service-role", f"arn:aws:iam::{account_id}:role/{codebuild_role_name}",
            "--region", aws_region
        ], env=cli_env)
    else:
        print(f"CodeBuild project exists: {codebuild_project_name}")

    # 9. Trigger CodeBuild Build
    print_step("Starting CodeBuild Image Build")
    b_start = run_cmd(["aws", "codebuild", "start-build", "--project-name", codebuild_project_name, "--region", aws_region], env=cli_env)
    build_id = json.loads(b_start.stdout)["build"]["id"]
    print(f"Build ID: {build_id}")
    print("Waiting for Docker image build and push to Amazon ECR...")

    while True:
        time.sleep(10)
        b_poll = run_cmd(["aws", "codebuild", "batch-get-builds", "--ids", build_id, "--region", aws_region], env=cli_env)
        b_info = json.loads(b_poll.stdout)["builds"][0]
        status = b_info["buildStatus"]
        phase = b_info.get("currentPhase", "")
        print(f"  [CodeBuild] Phase: {phase} | Status: {status}")
        if status != "IN_PROGRESS":
            if status == "SUCCEEDED":
                print("Container build and ECR push SUCCEEDED!")
                break
            else:
                print(f"[FATAL] Build failed with status: {status}")
                sys.exit(1)

    # 10. Ensure Lambda Execution Role
    print_step("Ensuring Lambda Service Role")
    lambda_role_arn = f"arn:aws:iam::{account_id}:role/{lambda_role_name}"
    l_role_check = run_cmd(["aws", "iam", "get-role", "--role-name", lambda_role_name], check=False, env=cli_env)
    if l_role_check.returncode != 0:
        print(f"Creating Lambda IAM role: {lambda_role_name}")
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]
        }
        trust_file = ROOT_DIR / "_temp_lambda_trust.json"
        with open(trust_file, "w") as f:
            json.dump(trust_policy, f)
        run_cmd(["aws", "iam", "create-role", "--role-name", lambda_role_name, "--assume-role-policy-document", f"file://{trust_file}"], env=cli_env)
        trust_file.unlink(missing_ok=True)

        run_cmd(["aws", "iam", "attach-role-policy", "--role-name", lambda_role_name, "--policy-arn", "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"], env=cli_env)
        time.sleep(10)
    else:
        print(f"Lambda execution role exists: {lambda_role_name}")

    # 11. Prepare Lambda Environment Variables
    print_step("Configuring Lambda Environment Variables")
    lambda_env_vars = {
        "PORT": "8080",
        "AWS_LWA_PORT": "8080",
        "HOST": "0.0.0.0",
        "ENVIRONMENT": "production",
    }
    # Pass along all configuration keys from .env (excluding AWS credential keys)
    for k, v in env_file_data.items():
        if k in {"AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_REGION", "AWS_DEFAULT_REGION", "PORT"}:
            continue
        lambda_env_vars[k] = v

    env_config_path = ROOT_DIR / "_temp_lambda_env.json"
    with open(env_config_path, "w", encoding="utf-8") as f:
        json.dump({"Variables": lambda_env_vars}, f, indent=2)

    # 12. Create or Update Lambda Function
    print_step("Deploying AWS Lambda Function")
    l_func_check = run_cmd(["aws", "lambda", "get-function", "--function-name", lambda_func_name, "--region", aws_region], check=False, env=cli_env)
    
    if l_func_check.returncode != 0:
        print(f"Creating Lambda function: {lambda_func_name}")
        run_cmd([
            "aws", "lambda", "create-function",
            "--function-name", lambda_func_name,
            "--package-type", "Image",
            "--code", f"ImageUri={full_image_uri}",
            "--role", lambda_role_arn,
            "--timeout", "150",
            "--memory-size", "1008",
            "--environment", f"file://{env_config_path}",
            "--region", aws_region
        ], env=cli_env)
        print("Waiting for Lambda creation...")
        run_cmd(["aws", "lambda", "wait", "function-active-v2", "--function-name", lambda_func_name, "--region", aws_region], env=cli_env)
    else:
        print(f"Updating existing Lambda function code: {full_image_uri}")
        run_cmd([
            "aws", "lambda", "update-function-code",
            "--function-name", lambda_func_name,
            "--image-uri", full_image_uri,
            "--region", aws_region
        ], env=cli_env)
        print("Waiting for code update to complete...")
        run_cmd(["aws", "lambda", "wait", "function-updated-v2", "--function-name", lambda_func_name, "--region", aws_region], env=cli_env)

    code_only = "--code-only" in sys.argv
    if code_only:
        print("[INFO] Code-only deployment mode: skipping Lambda environment variables and configuration updates.")
    else:
        print("Updating Lambda function configuration (env vars, memory, timeout)...")
        run_cmd([
            "aws", "lambda", "update-function-configuration",
            "--function-name", lambda_func_name,
            "--timeout", "150",
            "--memory-size", "1008",
            "--environment", f"file://{env_config_path}",
            "--region", aws_region
        ], env=cli_env)
        run_cmd(["aws", "lambda", "wait", "function-updated-v2", "--function-name", lambda_func_name, "--region", aws_region], env=cli_env)

    env_config_path.unlink(missing_ok=True)

    # 13. Ensure Lambda Function URL
    print_step("Configuring Public HTTPS Function URL")
    url_check = run_cmd(["aws", "lambda", "get-function-url-config", "--function-name", lambda_func_name, "--region", aws_region], check=False, env=cli_env)
    
    if url_check.returncode != 0:
        cors_file = ROOT_DIR / "_temp_cors.json"
        with open(cors_file, "w") as f:
            json.dump({"AllowOrigins": ["*"], "AllowHeaders": ["*"], "AllowMethods": ["*"]}, f)
        url_create = run_cmd([
            "aws", "lambda", "create-function-url-config",
            "--function-name", lambda_func_name,
            "--auth-type", "NONE",
            "--cors", f"file://{cors_file}",
            "--region", aws_region
        ], env=cli_env)
        cors_file.unlink(missing_ok=True)
        function_url = json.loads(url_create.stdout)["FunctionUrl"]
    else:
        function_url = json.loads(url_check.stdout)["FunctionUrl"]

    # 14. Ensure Public Invocation Permissions
    print_step("Ensuring Public URL Invocation Permissions")
    # Permission 1: lambda:InvokeFunctionUrl
    p1 = run_cmd([
        "aws", "lambda", "add-permission",
        "--function-name", lambda_func_name,
        "--statement-id", "FunctionURLAllowPublicAccess",
        "--action", "lambda:InvokeFunctionUrl",
        "--principal", "*",
        "--function-url-auth-type", "NONE",
        "--region", aws_region
    ], check=False, env=cli_env)
    if p1.returncode == 0:
        print("Granted lambda:InvokeFunctionUrl permission.")

    # Permission 2: lambda:InvokeFunction with InvokedViaFunctionUrl
    p2 = run_cmd([
        "aws", "lambda", "add-permission",
        "--function-name", lambda_func_name,
        "--statement-id", "UrlPolicyInvokeFunction",
        "--action", "lambda:InvokeFunction",
        "--principal", "*",
        "--invoked-via-function-url",
        "--region", aws_region
    ], check=False, env=cli_env)
    if p2.returncode == 0:
        print("Granted lambda:InvokeFunction (InvokedViaFunctionUrl) permission.")

    # 15. Verify Live Deployment
    print_step("Verifying Live Deployment")
    print(f"Target URL: {function_url}")
    print("Testing GET /health (waiting for cold start if needed)...")
    
    health_url = function_url.rstrip("/") + "/health"
    try:
        import urllib.request
        req = urllib.request.Request(health_url, headers={"User-Agent": "DeployScript/1.0"})
        with urllib.request.urlopen(req, timeout=35) as resp:
            content = resp.read().decode("utf-8")
            print(f"Health Response (HTTP {resp.status}): {content}")
    except Exception as e:
        print(f"[WARN] Health request returned: {e}")
        print("Note: If cold start took slightly longer, test manually with curl.")

    print_step("Deployment Succeeded!")
    print(f">> Service Live URL: {function_url}")
    print(f">> Health Check:    {health_url}")
    print(f">> Internal API Key: {env_file_data.get('INTERNAL_API_KEY', 'sample_secret_key_123')}\n")


if __name__ == "__main__":
    main()
