import pytest
from candle_store import create_app

@pytest.fixture
def app():
    app = create_app('default')
    app.config.update({
        'TESTING': True,
        'WTF_CSRF_ENABLED': False,
        'LOGIN_DISABLED': True,
    })
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

def test_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Candle' in response.data  # Adjust as needed for your home page content 