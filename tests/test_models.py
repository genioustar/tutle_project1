from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.models.blog import BlogPost
from src.models.shopping import ShoppingItem


# --- ShoppingItem 테스트 ---

def test_shopping_item_price_parsing():
    """한국 가격 문자열 파싱 검증."""
    item = ShoppingItem(
        uid=1,
        product_name="테스트 상품",
        page_url="https://shopping.naver.com/item/1",
        review_count="1,234개",
        price="12,900원",
    )
    assert item.price == 12900
    assert item.review_count == 1234


def test_shopping_item_integer_passthrough():
    """정수 값 그대로 통과 검증."""
    item = ShoppingItem(
        uid=2,
        product_name="상품",
        page_url="https://shopping.naver.com/item/2",
        review_count=100,
        price=5000,
    )
    assert item.price == 5000
    assert item.review_count == 100


def test_shopping_item_uid_starts_from_one():
    """uid=1 생성 시 uid==1 확인 (CMN-04: uid는 1부터 시작).

    uid 자체는 단순 int 필드로 모델이 강제하지 않는다.
    실제 순번(1부터 시작) 부여는 Phase 2 크롤러에서
    enumerate(items, start=1)로 처리하며, 모델은 전달받은 값을 그대로 저장한다.
    """
    item = ShoppingItem(
        uid=1,
        product_name="상품",
        page_url="https://example.com",
        review_count=0,
        price=0,
    )
    assert item.uid == 1


def test_shopping_item_missing_uid_raises():
    """uid 누락 시 ValidationError."""
    with pytest.raises(ValidationError):
        ShoppingItem(
            product_name="상품",
            page_url="https://example.com",
            review_count=0,
            price=0,
        )


def test_shopping_item_missing_product_name_raises():
    """product_name 누락 시 ValidationError."""
    with pytest.raises(ValidationError):
        ShoppingItem(uid=1, page_url="https://example.com", review_count=0, price=0)


def test_shopping_item_non_digit_string_raises():
    """숫자 없는 문자열 → ValidationError 발생 (WR-02: 조용한 0 반환 금지)."""
    with pytest.raises(ValidationError):
        ShoppingItem(
            uid=1,
            product_name="상품",
            page_url="https://example.com",
            review_count="리뷰없음",
            price="가격미정",
        )


# --- BlogPost 테스트 ---

def test_blog_post_creation():
    """BlogPost 정상 생성 검증."""
    post = BlogPost(
        uid=1,
        author="홍길동",
        is_ad=True,
        title="맛집 후기",
        url="https://blog.naver.com/xxx/1234",
    )
    assert post.uid == 1
    assert post.is_ad is True
    assert post.author == "홍길동"


def test_blog_post_missing_field_raises():
    """필수 필드 누락 시 ValidationError."""
    with pytest.raises(ValidationError):
        BlogPost(uid=1, author="홍길동", is_ad=False, title="제목")
        # url 누락


def test_blog_post_is_ad_false():
    """is_ad=False 케이스."""
    post = BlogPost(
        uid=2,
        author="김철수",
        is_ad=False,
        title="일반 포스트",
        url="https://blog.naver.com/yyy/5678",
    )
    assert post.is_ad is False
