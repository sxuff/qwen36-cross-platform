import json
import httpx
import pytest
from qwen36_bench.client import OpenAIStreamingClient

@pytest.mark.asyncio
async def test_sse_parser_handles_content_usage_and_done():
    body='data: '+json.dumps({"choices":[{"delta":{"content":"hi"},"finish_reason":None}]})+'\n\n'
    body+='data: '+json.dumps({"choices":[],"usage":{"prompt_tokens":2,"completion_tokens":1,"total_tokens":3},"server_metrics":{"prefill_tokens_per_second":42.0}})+'\n\n'
    body+='data: [DONE]\n\n'
    response=httpx.Response(200,content=body.encode())
    client=OpenAIStreamingClient("http://example","x")
    events=[event async for event in client._events(response)]
    assert events[0]["choices"][0]["delta"]["content"]=="hi"
    assert events[1]["usage"]["total_tokens"]==3
