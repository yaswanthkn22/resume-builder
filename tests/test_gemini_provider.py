from unittest.mock import Mock

import httpx
import pytest

from src.config import settings
from src.providers.gemini_provider import GeminiProvider


@pytest.mark.asyncio
@pytest.mark.parametrize('location,host', [
    ('global', 'aiplatform.googleapis.com'),
    ('us-central1', 'us-central1-aiplatform.googleapis.com'),
])
async def test_vertex_uses_adc_without_output_token_limit(monkeypatch, location, host):
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_PROJECT', 'test-project')
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_LOCATION', location)
    monkeypatch.setattr(settings, 'GOOGLE_SERVICE_ACCOUNT_JSON', '')
    credentials = Mock()
    credentials.before_request.side_effect = lambda request, method, url, headers: headers.update(
        {'authorization': 'Bearer test-token'}
    )
    adc = Mock(return_value=(credentials, 'test-project'))
    monkeypatch.setattr('src.providers.gemini_provider.google.auth.default', adc)
    requests = []

    async def post(client, url, *, headers, json):
        requests.append((url, headers, json))
        return httpx.Response(200, request=httpx.Request('POST', url), json={
            'candidates': [{'content': {'parts': [{'text': 'hidden', 'thought': True}, {'text': 'Resume'}]}}]
        })

    monkeypatch.setattr(httpx.AsyncClient, 'post', post)
    provider = GeminiProvider(api_key='', default_model='gemini-3.5-flash')
    for limit in (None, 10000, 1000):
        kwargs = {} if limit is None else {'max_tokens': limit}
        assert await provider.generate(messages=[{'role': 'user', 'content': 'hello'}], **kwargs) == 'Resume'

    assert all('maxOutputTokens' not in request[2]['generationConfig'] for request in requests)
    assert requests[0][0] == f'https://{host}/v1/projects/test-project/locations/{location}/publishers/google/models/gemini-3.5-flash:generateContent'
    assert requests[0][1] == {'authorization': 'Bearer test-token'}
    adc.assert_called_once()


@pytest.mark.asyncio
async def test_api_key_path_still_supported(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_PROJECT', '')

    async def post(client, url, *, headers, json):
        assert url == 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent'
        assert headers == {'x-goog-api-key': 'test-key'}
        assert 'maxOutputTokens' not in json['generationConfig']
        assert json['systemInstruction']['parts'][0]['text'] == 'writer'
        return httpx.Response(200, request=httpx.Request('POST', url), json={
            'candidates': [{'content': {'parts': [{'text': 'Resume'}]}}]
        })

    monkeypatch.setattr(httpx.AsyncClient, 'post', post)
    provider = GeminiProvider(api_key='test-key', default_model='models/gemini-3.5-flash')
    assert await provider.generate(messages=[{'role': 'user', 'content': 'hello'}], system_prompt='writer') == 'Resume'


@pytest.mark.asyncio
async def test_missing_key_without_project_fails(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_PROJECT', '')
    with pytest.raises(ValueError, match='not configured or dummy'):
        await GeminiProvider(api_key='').generate(messages=[])


@pytest.mark.asyncio
async def test_vertex_uses_service_account_json_when_configured(monkeypatch):
    sa_payload = '{"type":"service_account","project_id":"test-project","client_email":"sa@test.iam.gserviceaccount.com","private_key":"k"}'
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_PROJECT', 'test-project')
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_LOCATION', 'global')
    monkeypatch.setattr(settings, 'GOOGLE_SERVICE_ACCOUNT_JSON', sa_payload)
    credentials = Mock()
    credentials.before_request.side_effect = lambda request, method, url, headers: headers.update(
        {'authorization': 'Bearer sa-token'}
    )
    from_info = Mock(return_value=credentials)
    adc = Mock(side_effect=AssertionError('ADC should not be called when GOOGLE_SERVICE_ACCOUNT_JSON is set'))
    monkeypatch.setattr('src.providers.gemini_provider.service_account.Credentials.from_service_account_info', from_info)
    monkeypatch.setattr('src.providers.gemini_provider.google.auth.default', adc)

    async def post(client, url, *, headers, json):
        assert headers == {'authorization': 'Bearer sa-token'}
        return httpx.Response(200, request=httpx.Request('POST', url), json={
            'candidates': [{'content': {'parts': [{'text': 'Tailored'}]}}]
        })

    monkeypatch.setattr(httpx.AsyncClient, 'post', post)
    provider = GeminiProvider(api_key='', default_model='gemini-3.8-flash')
    assert await provider.generate(messages=[{'role': 'user', 'content': 'hello'}]) == 'Tailored'
    from_info.assert_called_once()
    assert from_info.call_args.args[0]['project_id'] == 'test-project'


@pytest.mark.asyncio
async def test_invalid_service_account_json_fails_cleanly(monkeypatch):
    monkeypatch.setattr(settings, 'GOOGLE_CLOUD_PROJECT', 'test-project')
    monkeypatch.setattr(settings, 'GOOGLE_SERVICE_ACCOUNT_JSON', '{not-json')
    provider = GeminiProvider(api_key='', default_model='gemini-3.8-flash')
    with pytest.raises(ValueError, match='Invalid GOOGLE_SERVICE_ACCOUNT_JSON'):
        await provider.generate(messages=[{'role': 'user', 'content': 'hello'}])


def test_gemini_provider_reuses_http_client_per_event_loop(monkeypatch):
    """GeminiProvider should reuse one keep-alive AsyncClient per running event loop."""
    import asyncio
    import httpx
    from src.providers.gemini_provider import GeminiProvider

    seen_clients = []

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    async def fake_post(self, url, headers=None, json=None):
        seen_clients.append(self)
        return FakeResponse()

    GeminiProvider._shared_http_clients = {}
    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    async def call_twice():
        p1 = GeminiProvider(api_key="test-key")
        p2 = GeminiProvider(api_key="test-key")
        await p1.generate([{"role": "user", "content": "hi"}], system_prompt="s")
        await p2.generate([{"role": "user", "content": "hi"}], system_prompt="s")

    asyncio.run(call_twice())
    asyncio.run(call_twice())

    assert len(seen_clients) == 4
    assert seen_clients[0] is seen_clients[1]
    assert seen_clients[2] is seen_clients[3]
    assert seen_clients[0] is not seen_clients[2]
