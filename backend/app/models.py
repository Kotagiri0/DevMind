from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Table, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

# Association tables
post_tags = Table('post_tags', Base.metadata,
                  Column('post_id', Integer, ForeignKey('posts.id', ondelete='CASCADE')),
                  Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'))
                  )

post_likes = Table('post_likes', Base.metadata,
                   Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE')),
                   Column('post_id', Integer, ForeignKey('posts.id', ondelete='CASCADE')),
                   Column('created_at', DateTime, default=datetime.utcnow)
                   )

user_favorites = Table('user_favorites', Base.metadata,
                       Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE')),
                       Column('post_id', Integer, ForeignKey('posts.id', ondelete='CASCADE')),
                       Column('created_at', DateTime, default=datetime.utcnow)
                       )

user_followers = Table('user_followers', Base.metadata,
                       Column('follower_id', Integer, ForeignKey('users.id', ondelete='CASCADE')),
                       Column('following_id', Integer, ForeignKey('users.id', ondelete='CASCADE')),
                       Column('created_at', DateTime, default=datetime.utcnow)
                       )


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    bio = Column(Text)
    avatar_url = Column(String(500))
    role = Column(String(20), default='user')  # user, moderator, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    posts = relationship('Post', back_populates='author', cascade='all, delete-orphan')
    comments = relationship('Comment', back_populates='author', cascade='all, delete-orphan')
    liked_posts = relationship('Post', secondary=post_likes, back_populates='liked_by')
    favorite_posts = relationship('Post', secondary=user_favorites, back_populates='favorited_by')

    # Following system
    following = relationship(
        'User',
        secondary=user_followers,
        primaryjoin=id == user_followers.c.follower_id,
        secondaryjoin=id == user_followers.c.following_id,
        backref='followers'
    )


class Post(Base):
    __tablename__ = 'posts'

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    content = Column(Text, nullable=False)
    slug = Column(String(250), unique=True, index=True)
    preview = Column(Text)
    cover_image = Column(String(500))
    author_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    views_count = Column(Integer, default=0)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    author = relationship('User', back_populates='posts')
    comments = relationship('Comment', back_populates='post', cascade='all, delete-orphan')
    tags = relationship('Tag', secondary=post_tags, back_populates='posts')
    liked_by = relationship('User', secondary=post_likes, back_populates='liked_posts')
    favorited_by = relationship('User', secondary=user_favorites, back_populates='favorite_posts')


class Comment(Base):
    __tablename__ = 'comments'

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    author_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=False)
    parent_id = Column(Integer, ForeignKey('comments.id', ondelete='CASCADE'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    author = relationship('User', back_populates='comments')
    post = relationship('Post', back_populates='comments')
    replies = relationship('Comment', backref='parent', remote_side=[id])


class Tag(Base):
    __tablename__ = 'tags'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    slug = Column(String(50), unique=True, index=True)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    posts = relationship('Post', secondary=post_tags, back_populates='tags')


class Community(Base):
    __tablename__ = 'communities'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    slug = Column(String(100), unique=True, index=True)
    description = Column(Text)
    avatar_url = Column(String(500))
    creator_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'))
    created_at = Column(DateTime, default=datetime.utcnow)


class Collection(Base):
    __tablename__ = 'collections'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)