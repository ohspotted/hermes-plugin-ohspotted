"""Unit tests for the OhSpotted plugin. The network is mocked."""

import io
import json
import urllib.error
import urllib.request

import hermes_plugin_ohspotted as plugin
import pytest
from hermes_plugin_ohspotted import _client


class FakeContext:
    def __init__(self, settings=None):
        self.settings = settings or {}
        self.providers, self.tools = [], {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_web_search_provider(self, provider):
        self.providers.append(provider)

    def register_tool(self, name, toolset, schema, handler, check_fn=None, **kwargs):
        self.tools[name] = {"toolset": toolset, "schema": schema, "handler": handler, "check_fn": check_fn}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Calls(list):
    """Records each request and answers it with the payload given to respond()."""

    def __init__(self, monkeypatch):
        super().__init__()
        self.monkeypatch = monkeypatch

    def respond(self, payload):
        def urlopen(request, timeout):
            self.append({"request": request, "timeout": timeout})
            return FakeResponse(json.dumps(payload).encode())

        self.monkeypatch.setattr(_client._OPENER, "open", urlopen)

    def fail(self, status, body):
        def urlopen(request, timeout):
            self.append({"request": request, "timeout": timeout})
            raise urllib.error.HTTPError(request.full_url, status, "error", {}, io.BytesIO(json.dumps(body).encode()))

        self.monkeypatch.setattr(_client._OPENER, "open", urlopen)

    def unreachable(self):
        def urlopen(request, timeout):
            raise urllib.error.URLError("down")

        self.monkeypatch.setattr(_client._OPENER, "open", urlopen)


@pytest.fixture
def calls(monkeypatch):
    return Calls(monkeypatch)


@pytest.fixture
def api_key(monkeypatch):
    monkeypatch.setattr(_client, "get_secret", lambda name, default=None: "test-key" if name == _client.KEY_ENV else default)


@pytest.fixture
def no_key(monkeypatch):
    monkeypatch.setattr(_client, "get_secret", lambda name, default=None: default)


def query(request):
    return dict(_client.urllib.parse.parse_qsl(_client.urllib.parse.urlsplit(request.full_url).query))


def assert_auth(request):
    assert request.get_header("User-agent").startswith("hermes-plugin-ohspotted/")
    assert request.get_header("Authorization") == "Bearer test-key"


def tools():
    ctx = FakeContext()
    plugin.register(ctx)
    return ctx.tools


def run(name, args):
    return json.loads(tools()[name]["handler"](args, task_id="t1"))


def test_register_declares_every_tool():
    registered = tools()
    assert sorted(registered) == sorted(['ohspotted_follow_page', 'ohspotted_list_pages', 'ohspotted_page', 'ohspotted_update_page', 'ohspotted_unfollow_page', 'ohspotted_page_signals', 'ohspotted_signals', 'ohspotted_mark_all_seen', 'ohspotted_usage'])
    for name, tool in registered.items():
        assert tool["toolset"] == "ohspotted"
        assert tool["schema"]["name"] == name
        assert tool["schema"]["parameters"]["type"] == "object"


def test_tools_hidden_without_key(no_key):
    assert all(tool["check_fn"]() is False for tool in tools().values())


def test_tools_shown_with_key(api_key):
    assert all(tool["check_fn"]() is True for tool in tools().values())


def test_missing_key_returns_an_error(no_key, calls):
    assert "OHSPOTTED_API_KEY" in run("ohspotted_usage", {})["error"]
    assert calls == []


def test_missing_required_argument(api_key, calls):
    assert "required" in run("ohspotted_follow_page", {})["error"]
    assert calls == []


@pytest.mark.parametrize("name,args,url", [
    ("ohspotted_usage", {}, "https://www.ohspotted.com/api/v1/usage"),
    ("ohspotted_list_pages", {"kind": "company", "page": 2, "limit": 10}, "https://www.ohspotted.com/api/v1/targets?kind=company&page=2&limit=10"),
    ("ohspotted_list_pages", {"url": "https://www.linkedin.com/company/example-co/"},
     "https://www.ohspotted.com/api/v1/targets?url=https%3A%2F%2Fwww.linkedin.com%2Fcompany%2Fexample-co%2F"),
    ("ohspotted_page", {"page_id": "t_123"}, "https://www.ohspotted.com/api/v1/targets/t_123"),
    ("ohspotted_page_signals", {"page_id": "t_123", "limit": 20, "unread": True}, "https://www.ohspotted.com/api/v1/targets/t_123/signals?limit=20&unread=1"),
    ("ohspotted_signals", {"unread": False}, "https://www.ohspotted.com/api/v1/signals?unread=0"),
    ("ohspotted_signals", {}, "https://www.ohspotted.com/api/v1/signals"),
])
def test_each_tool_calls_its_endpoint(api_key, calls, name, args, url):
    calls.respond({"ok": True})
    assert run(name, args) == {"ok": True}
    request = calls[0]["request"]
    assert request.full_url == url
    assert request.get_method() == "GET"
    assert_auth(request)


def test_api_error_message_is_returned(api_key, calls):
    calls.fail(401, {"error": {"code": "unauthorized", "message": "Missing or invalid API key."}})
    assert run("ohspotted_usage", {}) == {"error": "OhSpotted: Missing or invalid API key."}


def test_plain_error_string_is_returned(api_key, calls):
    calls.fail(429, {"error": "Too many requests"})
    assert run("ohspotted_usage", {}) == {"error": "OhSpotted: Too many requests"}


def test_network_error(api_key, calls):
    calls.unreachable()
    assert run("ohspotted_usage", {}) == {"error": "OhSpotted: could not reach the API"}


def sent_body(request):
    return json.loads(request.data)


@pytest.mark.parametrize("url", ["https://www.linkedin.com/company/example-co/", "linkedin.com/jobs/view/4012345678"])
def test_follow_page(api_key, calls, url):
    calls.respond({"id": "t_123"})
    assert run("ohspotted_follow_page", {"url": url}) == {"id": "t_123"}
    request = calls[0]["request"]
    assert (request.get_method(), request.full_url) == ("POST", "https://www.ohspotted.com/api/v1/targets")
    assert request.get_header("Content-type") == "application/json"
    assert sent_body(request) == {"url": url}
    assert_auth(request)


@pytest.mark.parametrize("url", ["https://www.linkedin.com/in/some-name/", "linkedin.com/in/some-name",
                                 "https://fr.linkedin.com/in/some-name?trk=x", "https://www.linkedin.com/pub/some-name/1/2/3"])
@pytest.mark.parametrize("name", ["ohspotted_follow_page", "ohspotted_list_pages"])
def test_profile_addresses_are_refused_before_any_request(api_key, calls, name, url):
    assert "not personal profiles" in run(name, {"url": url})["error"]
    assert calls == []


def test_list_pages_offers_only_companies_and_jobs():
    schema = tools()["ohspotted_list_pages"]["schema"]["parameters"]
    assert schema["properties"]["kind"]["enum"] == ["company", "job"]


def test_update_page_sends_only_what_changes(api_key, calls):
    calls.respond({})
    run("ohspotted_update_page", {"page_id": "t_123", "muted": True, "paused": None})
    request = calls[0]["request"]
    assert (request.get_method(), request.full_url) == ("PATCH", "https://www.ohspotted.com/api/v1/targets/t_123")
    assert sent_body(request) == {"muted": True}


def test_unfollow_page(api_key, calls):
    calls.respond({"deleted": True})
    assert run("ohspotted_unfollow_page", {"page_id": "t_123"}) == {"deleted": True}
    request = calls[0]["request"]
    assert (request.get_method(), request.full_url, request.data) == ("DELETE", "https://www.ohspotted.com/api/v1/targets/t_123", None)


def test_mark_all_seen(api_key, calls):
    calls.respond({"marked": 3})
    run("ohspotted_mark_all_seen", {})
    request = calls[0]["request"]
    assert (request.get_method(), request.full_url) == ("POST", "https://www.ohspotted.com/api/v1/signals/seen")
    assert sent_body(request) == {}


def test_page_id_is_escaped_in_the_path(api_key, calls):
    calls.respond({})
    run("ohspotted_page", {"page_id": "../usage"})
    assert calls[0]["request"].full_url == "https://www.ohspotted.com/api/v1/targets/..%2Fusage"


@pytest.mark.parametrize("name", ["ohspotted_follow_page", "ohspotted_page", "ohspotted_update_page",
                                  "ohspotted_unfollow_page", "ohspotted_page_signals"])
def test_required_inputs_are_checked_before_any_request(api_key, calls, name):
    assert "is required" in run(name, {})["error"]
    assert calls == []


def test_manifest_lists_every_tool():
    from pathlib import Path

    manifest = (Path(__file__).resolve().parents[1] / "plugin.yaml").read_text()
    listed = {line.strip()[2:] for line in manifest.splitlines() if line.strip().startswith("- ohspotted_")}
    assert listed == set(tools())


def test_descriptions_stay_on_companies_and_jobs():
    # The plugin is about company and hiring signals: no tool describes following a person.
    for name, tool in tools().items():
        text = json.dumps(tool["schema"]).lower()
        assert "profile" not in text or "profile addresses are refused" in text or "not personal profiles" in text, name


def _redirect(url):
    handler = _client._SameOriginRedirects()
    request = urllib.request.Request(_client.BASE_URL + "/usage", headers={"Authorization": "Bearer test-key"})
    return handler.redirect_request(request, None, 302, "Found", {}, url)


@pytest.mark.parametrize("url", ["https://attacker.example/api/v1/usage", "http://www.ohspotted.com/api/v1/usage",
                                 "https://ohspotted.com/api/v1/usage"])
def test_a_redirect_off_the_api_host_is_refused(url):
    # The key must never follow a redirect to another host, or to plain http.
    with pytest.raises(_client.ApiError):
        _redirect(url)


def test_a_redirect_on_the_api_host_is_followed():
    follow = _redirect("https://www.ohspotted.com/api/v1/usage?page=2")
    assert follow.full_url == "https://www.ohspotted.com/api/v1/usage?page=2"


def test_requests_go_through_the_guarded_opener():
    assert any(isinstance(h, _client._SameOriginRedirects) for h in _client._OPENER.handlers)


def test_a_refused_redirect_comes_back_as_an_error(api_key, monkeypatch):
    def refuse(request, timeout):
        raise _client.ApiError("the API redirected to another address; the request was not followed")

    monkeypatch.setattr(_client._OPENER, "open", refuse)
    assert "redirected" in run("ohspotted_usage", {})["error"]
