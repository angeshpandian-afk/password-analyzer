import pytest

from app import create_app
from core.analyzer import analyze
from core.generator import SYMBOLS, passphrase, random_password
from core.report import build_text


@pytest.fixture
def client():
    return create_app().test_client()


@pytest.mark.parametrize("pw", ["123456", "password", "Password@123", "P@ssw0rd!", "qwerty123"])
def test_common_passwords_are_weak(pw):
    r = analyze(pw)
    assert r["is_common"] and r["score"] <= 30


@pytest.mark.parametrize("pw", ["aaaaaaaaaaaaaaaa", "abcdefghijklmnop", "abcabcabcabcabc"])
def test_long_patterns_are_not_strong(pw):
    assert analyze(pw)["score"] < 60


def test_strong_random_password():
    r = analyze("v7#Qm!zR2p@Lx9Wd$Kt")
    assert r["rating"] == "Very Strong" and not r["is_common"]


def test_personal_information_is_penalised():
    r = analyze("Kishore#Zq8!vLm2", ["Kishore P"])
    assert r["score"] < 40
    assert "Contains your personal information" in r["warnings"]


@pytest.mark.parametrize("bad", ["", None, 123, "x" * 129])
def test_invalid_input(bad):
    with pytest.raises(ValueError):
        analyze(bad)


def test_random_password_follows_options():
    for _ in range(100):
        pw = random_password(20)["password"]
        assert len(pw) == 20
        assert any(c.islower() for c in pw) and any(c.isupper() for c in pw)
        assert any(c.isdigit() for c in pw) and any(c in SYMBOLS for c in pw)
    assert random_password(16, upper=False, digits=False, symbols=False)["password"].islower()


def test_generated_passwords_rate_strong():
    for _ in range(100):
        assert analyze(random_password(18)["password"])["score"] >= 60
        assert analyze(passphrase(6)["password"])["score"] >= 60


def test_passphrase_word_count():
    assert len(passphrase(7)["password"].split("-")) == 7


def test_report_never_contains_password():
    secret = "Zebra!Quartz#9041xy"
    assert secret not in build_text(analyze(secret))


def test_pages_and_headers(client):
    for url in ["/", "/generator", "/awareness", "/workflow"]:
        res = client.get(url)
        assert res.status_code == 200
        assert "default-src 'self'" in res.headers["Content-Security-Policy"]


def test_api(client):
    res = client.post("/api/analyze", json={"password": "hello123"})
    assert res.status_code == 200 and "password" not in res.get_json()
    assert client.post("/api/analyze", json={}).status_code == 400
    assert client.post("/api/analyze", data="x").status_code == 400
    assert client.post("/api/analyze", json={"password": "x" * 9000}).status_code == 413
    assert len(client.get("/api/suggest").get_json()) == 3
    assert len(client.post("/api/generate", json={"mode": "passphrase"}).get_json()) == 5
    assert client.post("/api/generate", json={"length": 3}).status_code == 400
    assert client.post("/api/generate", json={"length": None}).status_code == 400


def test_report_downloads(client):
    pdf = client.post("/api/report/pdf", json={"password": "Test@12345"})
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")
    assert client.post("/api/report/txt", json={"password": "Test@12345"}).status_code == 200
    assert client.post("/api/report/exe", json={"password": "a"}).status_code == 404


@pytest.mark.parametrize("pw", ["Kishore@2001", "Rahulkumar#12345", "correct horse battery staple"])
def test_guessable_shapes_and_famous_phrases(pw):
    assert analyze(pw)["score"] < 40


def test_every_page_link_and_asset_resolves(client):
    import re
    for page in ["/", "/generator", "/awareness", "/workflow"]:
        html = client.get(page).get_data(as_text=True)
        links = re.findall(r'(?:href|src)="(/[^"]*)"', html)
        assert "/static/js/theme.js" in links and 'id="themeToggle"' in html
        for link in links:
            res = client.get(link)
            assert res.status_code == 200, f"{page} -> {link}"
            res.close()
