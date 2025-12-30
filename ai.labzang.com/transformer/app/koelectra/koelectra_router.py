"""
koELECTRA 감성분석 API 라우터
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from loguru import logger

from app.koelectra.koeletra_service import get_koelectra_service

router = APIRouter(
    prefix="/koelectra",
    tags=["koELECTRA 감성분석"]
)


# 요청 스키마
class SentimentRequest(BaseModel):
    """감성분석 요청 스키마"""
    text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="분석할 텍스트 (한국어)",
        example="이 영화 정말 재미있고 감동적이었어요!"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "text": "이 영화 정말 재미있고 감동적이었어요!"
            }
        }


class BatchSentimentRequest(BaseModel):
    """배치 감성분석 요청 스키마"""
    texts: List[str] = Field(
        ...,
        min_items=1,
        max_items=100,
        description="분석할 텍스트 리스트",
        example=[
            "이 영화 정말 재미있었어요!",
            "시간 낭비였습니다. 추천하지 않아요."
        ]
    )

    class Config:
        json_schema_extra = {
            "example": {
                "texts": [
                    "이 영화 정말 재미있었어요!",
                    "시간 낭비였습니다. 추천하지 않아요."
                ]
            }
        }


# 응답 스키마
class SentimentResponse(BaseModel):
    """감성분석 응답 스키마"""
    success: bool = True
    data: dict = Field(
        ...,
        description="감성분석 결과",
        example={
            "sentiment": "긍정",
            "confidence": 0.9876,
            "positive_score": 0.9876,
            "negative_score": 0.0124,
            "original_text": "이 영화 정말 재미있고 감동적이었어요!"
        }
    )


class BatchSentimentResponse(BaseModel):
    """배치 감성분석 응답 스키마"""
    success: bool = True
    total: int = Field(..., description="분석된 텍스트 개수")
    data: List[dict] = Field(..., description="감성분석 결과 리스트")


@router.post(
    "/analyze",
    response_model=SentimentResponse,
    summary="단일 텍스트 감성분석",
    description="입력된 한국어 텍스트의 감성(긍정/부정)을 분석합니다."
)
async def analyze_sentiment(request: SentimentRequest):
    """
    단일 텍스트 감성분석 API

    Postman에서 사용 예시:
    ```
    POST http://localhost:9020/koelectra/analyze
    Content-Type: application/json

    {
        "text": "이 영화 정말 재미있고 감동적이었어요!"
    }
    ```
    """
    try:
        service = get_koelectra_service()
        result = service.analyze_sentiment(request.text)
        
        return SentimentResponse(
            success=True,
            data=result
        )
    except ValueError as e:
        logger.warning(f"입력 검증 오류: {e}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"감성분석 오류: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"감성분석 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/batch",
    response_model=BatchSentimentResponse,
    summary="배치 감성분석",
    description="여러 텍스트를 한 번에 감성 분석합니다."
)
async def batch_analyze_sentiment(request: BatchSentimentRequest):
    """
    배치 감성분석 API

    Postman에서 사용 예시:
    ```
    POST http://localhost:9020/koelectra/batch
    Content-Type: application/json

    {
        "texts": [
            "이 영화 정말 재미있었어요!",
            "시간 낭비였습니다. 추천하지 않아요."
        ]
    }
    ```
    """
    try:
        service = get_koelectra_service()
        results = service.batch_analyze(request.texts)
        
        return BatchSentimentResponse(
            success=True,
            total=len(results),
            data=results
        )
    except Exception as e:
        logger.error(f"배치 감성분석 오류: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"배치 감성분석 중 오류가 발생했습니다: {str(e)}"
        )


@router.get(
    "/health",
    summary="서비스 상태 확인",
    description="koELECTRA 감성분석 서비스의 상태를 확인합니다."
)
async def health_check():
    """
    서비스 상태 확인 API

    Postman에서 사용 예시:
    ```
    GET http://localhost:9020/koelectra/health
    ```
    """
    try:
        service = get_koelectra_service()
        # 모델이 로드되어 있는지 확인
        if service._model is None:
            return {
                "status": "unhealthy",
                "message": "모델이 로드되지 않았습니다."
            }
        
        return {
            "status": "healthy",
            "model": "koELECTRA",
            "service": "sentiment-analysis",
            "device": str(service._device) if service._device else "unknown"
        }
    except Exception as e:
        logger.error(f"헬스 체크 오류: {e}")
        return {
            "status": "unhealthy",
            "message": str(e)
        }


