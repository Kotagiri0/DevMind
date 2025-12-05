import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import get_db
from app.models import Base
from faker import Faker

# Тестовая БД
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

fake = Faker()


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    yield TestClient(app)
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def auth_headers(client):
    """Создает пользователя и возвращает headers с токеном"""
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }
    client.post("/api/auth/register", json=user_data)

    login_data = {
        "username": "testuser",
        "password": "testpass123"
    }
    response = client.post("/api/auth/login", data=login_data)
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


# ============== AUTH TESTS ==============

def test_register_user(client):
    """Тест регистрации пользователя"""
    user_data = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "password123"
    }
    response = client.post("/api/auth/register", json=user_data)
    assert response.status_code == 201
    assert response.json()["username"] == "newuser"
    assert "hashed_password" not in response.json()


def test_register_duplicate_username(client):
    """Тест регистрации с существующим username"""
    user_data = {
        "username": "testuser",
        "email": "test1@example.com",
        "password": "password123"
    }
    client.post("/api/auth/register", json=user_data)

    user_data["email"] = "test2@example.com"
    response = client.post("/api/auth/register", json=user_data)
    assert response.status_code == 400


def test_login_success(client):
    """Тест успешного входа"""
    user_data = {
        "username": "logintest",
        "email": "login@example.com",
        "password": "password123"
    }
    client.post("/api/auth/register", json=user_data)

    login_data = {
        "username": "logintest",
        "password": "password123"
    }
    response = client.post("/api/auth/login", data=login_data)
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password(client):
    """Тест входа с неверным паролем"""
    user_data = {
        "username": "logintest",
        "email": "login@example.com",
        "password": "password123"
    }
    client.post("/api/auth/register", json=user_data)

    login_data = {
        "username": "logintest",
        "password": "wrongpassword"
    }
    response = client.post("/api/auth/login", data=login_data)
    assert response.status_code == 401


def test_get_current_user(client, auth_headers):
    """Тест получения текущего пользователя"""
    response = client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "testuser"


# ============== USER TESTS ==============

def test_get_users(client, auth_headers):
    """Тест получения списка пользователей"""
    response = client.get("/api/users", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_search_users(client, auth_headers):
    """Тест поиска пользователей"""
    response = client.get("/api/users?search=test", headers=auth_headers)
    assert response.status_code == 200
    results = response.json()
    assert len(results) > 0


def test_get_user_profile(client, auth_headers):
    """Тест получения профиля пользователя"""
    response = client.get("/api/users/testuser", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "testuser"
    assert "posts_count" in response.json()


def test_update_profile(client, auth_headers):
    """Тест обновления профиля"""
    update_data = {
        "full_name": "Updated Name",
        "bio": "New bio"
    }
    response = client.put("/api/users/me", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Name"


# ============== POST TESTS ==============

def test_create_post(client, auth_headers):
    """Тест создания поста"""
    post_data = {
        "title": "Test Post",
        "content": "This is test content for the post.",
        "tags": ["python", "testing"]
    }
    response = client.post("/api/posts", json=post_data, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["title"] == "Test Post"
    assert "slug" in response.json()


def test_get_posts(client, auth_headers):
    """Тест получения списка постов"""
    # Создаем пост
    post_data = {
        "title": "Test Post",
        "content": "Test content"
    }
    client.post("/api/posts", json=post_data, headers=auth_headers)

    response = client.get("/api/posts")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_get_post_by_slug(client, auth_headers):
    """Тест получения поста по slug"""
    post_data = {
        "title": "Unique Post Title",
        "content": "Test content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    response = client.get(f"/api/posts/{slug}")
    assert response.status_code == 200
    assert response.json()["slug"] == slug


def test_update_post(client, auth_headers):
    """Тест обновления поста"""
    post_data = {
        "title": "Original Title",
        "content": "Original content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    update_data = {
        "title": "Updated Title"
    }
    response = client.put(f"/api/posts/{slug}", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Title"


def test_delete_post(client, auth_headers):
    """Тест удаления поста"""
    post_data = {
        "title": "Post to Delete",
        "content": "This post will be deleted"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    response = client.delete(f"/api/posts/{slug}", headers=auth_headers)
    assert response.status_code == 204

    # Проверяем что пост удален
    get_response = client.get(f"/api/posts/{slug}")
    assert get_response.status_code == 404


def test_search_posts(client, auth_headers):
    """Тест поиска постов"""
    post_data = {
        "title": "Searchable Post",
        "content": "Content with unique keyword"
    }
    client.post("/api/posts", json=post_data, headers=auth_headers)

    response = client.get("/api/posts?search=Searchable")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_like_post(client, auth_headers):
    """Тест лайка поста"""
    post_data = {
        "title": "Post to Like",
        "content": "Content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    response = client.post(f"/api/posts/{slug}/like", headers=auth_headers)
    assert response.status_code == 200

    # Проверяем что лайк добавлен
    post_response = client.get(f"/api/posts/{slug}", headers=auth_headers)
    assert post_response.json()["is_liked"] == True


def test_favorite_post(client, auth_headers):
    """Тест добавления в избранное"""
    post_data = {
        "title": "Post to Favorite",
        "content": "Content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    response = client.post(f"/api/posts/{slug}/favorite", headers=auth_headers)
    assert response.status_code == 200

    # Проверяем список избранного
    favorites_response = client.get("/api/posts/favorites/my", headers=auth_headers)
    assert len(favorites_response.json()) > 0


# ============== COMMENT TESTS ==============

def test_create_comment(client, auth_headers):
    """Тест создания комментария"""
    post_data = {
        "title": "Post with Comment",
        "content": "Content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    comment_data = {
        "content": "This is a test comment"
    }
    response = client.post(f"/api/posts/{slug}/comments", json=comment_data, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["content"] == "This is a test comment"


def test_get_comments(client, auth_headers):
    """Тест получения комментариев"""
    post_data = {
        "title": "Post with Comments",
        "content": "Content"
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    slug = create_response.json()["slug"]

    comment_data = {"content": "Test comment"}
    client.post(f"/api/posts/{slug}/comments", json=comment_data, headers=auth_headers)

    response = client.get(f"/api/posts/{slug}/comments")
    assert response.status_code == 200
    assert len(response.json()) > 0


# ============== INTEGRATION TESTS ==============

def test_full_post_workflow(client, auth_headers):
    """Интеграционный тест полного цикла работы с постом"""
    # 1. Создание поста
    post_data = {
        "title": "Full Workflow Post",
        "content": "Complete workflow test",
        "tags": ["workflow", "test"]
    }
    create_response = client.post("/api/posts", json=post_data, headers=auth_headers)
    assert create_response.status_code == 201
    slug = create_response.json()["slug"]

    # 2. Получение поста
    get_response = client.get(f"/api/posts/{slug}")
    assert get_response.status_code == 200

    # 3. Лайк
    like_response = client.post(f"/api/posts/{slug}/like", headers=auth_headers)
    assert like_response.status_code == 200

    # 4. Комментарий
    comment_data = {"content": "Great post!"}
    comment_response = client.post(f"/api/posts/{slug}/comments", json=comment_data, headers=auth_headers)
    assert comment_response.status_code == 201

    # 5. Избранное
    favorite_response = client.post(f"/api/posts/{slug}/favorite", headers=auth_headers)
    assert favorite_response.status_code == 200

    # 6. Обновление
    update_data = {"title": "Updated Workflow Post"}
    update_response = client.put(f"/api/posts/{slug}", json=update_data, headers=auth_headers)
    assert update_response.status_code == 200

    # 7. Проверка финального состояния
    final_response = client.get(f"/api/posts/{slug}", headers=auth_headers)
    assert final_response.json()["is_liked"] == True
    assert final_response.json()["is_favorited"] == True
    assert final_response.json()["comments_count"] == 1


# ============== HEALTH CHECK TEST ==============

def test_health_check(client):
    """Тест health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"