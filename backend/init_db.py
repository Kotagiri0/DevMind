"""
Скрипт для инициализации БД с тестовыми данными
Использование: python init_db.py
"""

from app.database import SessionLocal, engine
from app.models import Base, User, Post, Comment, Tag
from app.auth import get_password_hash
from slugify import slugify
from faker import Faker
import random

fake = Faker()


def init_database():
    """Создать таблицы и заполнить тестовыми данными"""
    print("🚀 Инициализация базы данных...")

    # Создание таблиц
    Base.metadata.create_all(bind=engine)
    print("✅ Таблицы созданы")

    db = SessionLocal()

    try:
        # Проверка существующих данных
        if db.query(User).first():
            print("⚠️  База данных уже содержит данные. Пропускаю инициализацию.")
            return

        # Создание админа
        admin = User(
            username="admin",
            email="admin@devmind.com",
            full_name="Admin User",
            bio="Администратор платформы DevMind",
            hashed_password=get_password_hash("admin123"),
            role="admin"
        )
        db.add(admin)
        print("👤 Создан администратор (login: admin, password: admin123)")

        # Создание тестовых пользователей
        users = [admin]
        for i in range(10):
            user = User(
                username=fake.user_name() + str(i),
                email=fake.email(),
                full_name=fake.name(),
                bio=fake.text(max_nb_chars=200),
                hashed_password=get_password_hash("password123"),
                role="user" if i < 8 else "moderator"
            )
            users.append(user)
            db.add(user)

        db.commit()
        print(f"✅ Создано {len(users)} пользователей")

        # Создание тегов
        tag_names = [
            "Python", "JavaScript", "TypeScript", "React", "Vue",
            "FastAPI", "Django", "Node.js", "DevOps", "Docker",
            "Kubernetes", "AWS", "Machine Learning", "AI", "Data Science",
            "Web Development", "Mobile", "Backend", "Frontend", "Database"
        ]

        tags = []
        for name in tag_names:
            tag = Tag(
                name=name,
                slug=slugify(name),
                description=f"Все статьи о {name}"
            )
            tags.append(tag)
            db.add(tag)

        db.commit()
        print(f"✅ Создано {len(tags)} тегов")

        # Создание постов
        posts = []
        for i in range(30):
            author = random.choice(users)
            post_tags = random.sample(tags, k=random.randint(1, 4))

            title = fake.sentence(nb_words=6)
            post = Post(
                title=title,
                slug=slugify(title) + f"-{i}",
                content="\n\n".join([fake.paragraph(nb_sentences=5) for _ in range(5)]),
                preview=fake.text(max_nb_chars=200),
                author_id=author.id,
                is_published=True,
                views_count=random.randint(0, 1000)
            )
            post.tags.extend(post_tags)
            posts.append(post)
            db.add(post)

        db.commit()
        print(f"✅ Создано {len(posts)} постов")

        # Создание комментариев
        comments_count = 0
        for post in random.sample(posts, k=20):
            for _ in range(random.randint(1, 5)):
                author = random.choice(users)
                comment = Comment(
                    content=fake.text(max_nb_chars=300),
                    author_id=author.id,
                    post_id=post.id
                )
                db.add(comment)
                comments_count += 1

        db.commit()
        print(f"✅ Создано {comments_count} комментариев")

        # Создание лайков и избранного
        for post in posts:
            # Лайки
            likers = random.sample(users, k=random.randint(0, 7))
            for user in likers:
                if post not in user.liked_posts:
                    user.liked_posts.append(post)

            # Избранное
            favoriters = random.sample(users, k=random.randint(0, 3))
            for user in favoriters:
                if post not in user.favorite_posts:
                    user.favorite_posts.append(post)

        db.commit()
        print("✅ Добавлены лайки и избранное")

        # Создание подписок
        for user in users[1:]:  # Все кроме админа
            followers = random.sample([u for u in users if u != user], k=random.randint(0, 5))
            for follower in followers:
                if user not in follower.following:
                    follower.following.append(user)

        db.commit()
        print("✅ Добавлены подписки")

        print("\n" + "=" * 50)
        print("🎉 База данных успешно инициализирована!")
        print("=" * 50)
        print("\n📊 Статистика:")
        print(f"  Пользователей: {len(users)}")
        print(f"  Тегов: {len(tags)}")
        print(f"  Постов: {len(posts)}")
        print(f"  Комментариев: {comments_count}")
        print("\n🔑 Тестовые аккаунты:")
        print("  Admin: admin / admin123")
        print("  User:  любой пользователь / password123")
        print("\n🌐 Запустите сервер: uvicorn app.main:app --reload")
        print("📖 Документация: http://localhost:8000/docs")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_database()