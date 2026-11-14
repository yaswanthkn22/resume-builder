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
