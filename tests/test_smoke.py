from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_pages():
    for route in ('/', '/about', '/missions', '/satellite-tracker',
                  '/earth-observation', '/observatory', '/research', '/journal',
                  '/contact', '/admin', '/health'):
        r = client.get(route)
        assert r.status_code == 200, (route, r.status_code, r.text[:300])


def test_legal_disclosures_and_brand():
    home = client.get('/').text
    assert 'NorthByte Norway Tec Ltd.' in home
    assert 'House of Yegin' in home
    assert 'NorthByte Space Agency' in home


def test_journal_seed():
    page = client.get('/journal').text
    assert 'Introducing NorthByte Space Agency' in page
    assert client.get('/journal/a-new-chapter-for-northbyte').status_code == 200
    assert client.get('/journal/does-not-exist').status_code == 404


def test_csrf_contact():
    # Direct POST without matching session CSRF must fail.
    r = client.post('/contact', data={'name':'X', 'email':'x@example.com', 'subject':'test', 'message':'hello there'})
    assert r.status_code == 403


def test_satellite_invalid_group():
    r = client.get('/api/satellites?group=INVALID')
    assert r.status_code == 400


def test_health():
    r = client.get('/health')
    assert r.json()['status'] == 'ok'


def test_session_sha256_and_legacy_rejection():
    import base64
    import hashlib
    import json
    from itsdangerous import TimestampSigner, BadSignature
    from app import SECRET
    c=TestClient(app)
    r=c.get('/contact')
    assert r.status_code==200
    signed=c.cookies.get('nsa_session')
    assert signed
    payload=TimestampSigner(SECRET,digest_method=hashlib.sha256).unsign(signed)
    assert json.loads(base64.b64decode(payload)).get('csrf')
    legacy=TimestampSigner(SECRET,digest_method=hashlib.sha1).sign(base64.b64encode(json.dumps({'admin':True,'csrf':'test-only'}).encode())).decode()
    c=TestClient(app)
    c.cookies.set('nsa_session',legacy)
    assert c.post('/admin/inquiries/delete',data={'id':-1,'csrf':'test-only'}).status_code==403
