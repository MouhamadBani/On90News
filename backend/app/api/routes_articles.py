from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.core.schemas import ArticleListResponse, ArticleOut
from app.db.session import get_session
from app.services.search_service import get_article_by_id_with_score, list_articles_with_scores

router = APIRouter(tags=["articles"])


@router.get("/articles", response_model=ArticleListResponse)
def list_articles(
    keyword: str | None = Query(default=None, max_length=300),
    company: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> ArticleListResponse:
    return list_articles_with_scores(
        session=session,
        keyword=keyword,
        company_filter=company,
        limit=limit,
        offset=offset,
        persist_scores=False,
    )


@router.get("/articles/{article_id}", response_model=ArticleOut)
def get_article(article_id: int, session: Session = Depends(get_session)) -> ArticleOut:
    article = get_article_by_id_with_score(session=session, article_id=article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article

