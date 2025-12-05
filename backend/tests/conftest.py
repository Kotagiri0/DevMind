"""
Pytest конфигурация и общие fixtures для тестов
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from faker import Faker

from app.main import app
from app.database import get_db
from app.models import Base, User
from app.auth import get_password_hash

# Тестовая БД (SQLite в памяти для быстрых тестов)
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

fake = Faker()


def override_get_db():
    """Override для dependency injection"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


# Override dependency
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def db():
    """Создает чистую БД для каждого теста"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client():
    """TestClient с чистой БД"""
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(db):
    """Создает тестового пользователя в БД"""
    user = User(
        username="testuser",
        email="test@example.com",
        full_name="Test User",
        hashed_password=get_password_hash("testpass123"),
        role="user"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_admin(db):
    """Создает тестового администратора"""
    admin = User(
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=get_password_hash("admin123"),
        role="admin"
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@pytest.fixture
def auth_headers(client):
    """Возвращает headers с JWT токеном для авторизованного пользователя"""
    # Регистрация
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }
    client.post("/api/auth/register", json=user_data)

    # Вход
    login_data = {
        "username": "testuser",
        "password": "testpass123"
    }
    response = client.post("/api/auth/login", data=login_data)
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client):
    """Возвращает headers с JWT токеном для администратора"""
    # Регистрация админа (нужно вручную установить роль через БД)
    user_data = {
        "username": "admin",
        "email": "admin@example.com",
        "password": "admin123"
    }
    client.post("/api/auth/register", json=user_data)

    # Обновляем роль на admin через БД
    db = TestingSessionLocal()
    user = db.query(User).filter(User.username == "admin").first()
    user.role = "admin"
    db.commit()
    db.close()

    # Вход
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    response = client.post("/api/auth/login", data=login_data)
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_post_data():
    """Данные для создания тестового поста"""
    return {
        "title": fake.sentence(nb_words=6),
        "content": fake.text(max_nb_chars=500),
        "preview": fake.text(max_nb_chars=150),
        "tags": ["python", "testing"],
        "is_published": True
    }


@pytest.fixture
def multiple_users(db):
    """Создает несколько тестовых пользователей"""
    users = []
    for i in range(5):
        user = User(
            username=f"user{i}",
            email=f"user{i}@example.com",
            full_name=f"User {i}",
            hashed_password=get_password_hash("password123"),
            role="user"
        )
        db.add(user)
        users.append(user)

    db.commit()
    for user in users:
        db.refresh(user)

    return users


# Markers для категоризации тестов
def pytest_configure(config):
    """Регистрируем custom markers"""
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: integration tests")
    config.addinivalue_line("markers", "unit: unit tests")
    config.addinivalue_line("markers", "api: API endpoint tests")
    config.addinivalue_line("markers", "auth: authentication tests")


# Hooks для красивого вывода
def pytest_report_header(config):
    """Добавляем информацию в header отчета"""
    return [
        "DevMind Backend Tests",
        f"Database: {SQLALCHEMY_TEST_DATABASE_URL}",
        "=" * 60
    ]