from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime
from typing import Optional, List


# User Schemas
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None
    bio: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    id: int
    avatar_url: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserProfile(UserResponse):
    posts_count: int = 0
    followers_count: int = 0
    following_count: int = 0


# Post Schemas
class PostBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=10)
    preview: Optional[str] = None
    cover_image: Optional[str] = None
    is_published: bool = True


class PostCreate(PostBase):
    tags: List[str] = []


class PostUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    content: Optional[str] = Field(None, min_length=10)
    preview: Optional[str] = None
    cover_image: Optional[str] = None
    is_published: Optional[bool] = None
    tags: Optional[List[str]] = None


class TagResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class PostResponse(PostBase):
    id: int
    slug: str
    author_id: int
    views_count: int
    created_at: datetime
    updated_at: datetime
    tags: List[TagResponse] = []
    likes_count: int = 0
    comments_count: int = 0

    class Config:
        from_attributes = True


class PostDetailResponse(PostResponse):
    author: UserResponse
    is_liked: bool = False
    is_favorited: bool = False


# Comment Schemas
class CommentBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class CommentCreate(CommentBase):
    parent_id: Optional[int] = None


class CommentResponse(CommentBase):
    id: int
    author_id: int
    post_id: int
    parent_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    author: UserResponse

    class Config:
        from_attributes = True


# Tag Schemas
class TagCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    description: Optional[str] = None


# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


# Pagination
class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(10, ge=1, le=100)


class PaginatedResponse(BaseModel):
    items: List
    total: int
    skip: int
    limit: int

    @property
    def has_next(self) -> bool:
        return (self.skip + self.limit) < self.total