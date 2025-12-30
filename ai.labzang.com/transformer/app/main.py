"""
Transformer Service - FastAPI 애플리케이션
koELECTRA 감성분석 서비스
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

try:
    from app.koelectra.koelectra_router import router as koelectra_router
except ImportError as e:
    logger.warning(f"koelectra_router를 불러올 수 없습니다: {e}")
    koelectra_router = None

# FastAPI 앱 생성
app = FastAPI(
    title="Transformer Service API",
    description="koELECTRA 기반 한국어 감성분석 API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
if koelectra_router is not None:
    app.include_router(koelectra_router)
    logger.info("koELECTRA 라우터가 등록되었습니다.")
else:
    logger.warning("koELECTRA 라우터를 등록할 수 없습니다.")


@app.get("/", tags=["Root"])
async def root():
    """루트 엔드포인트"""
    return {
        "message": "Transformer Service API",
        "version": "1.0.0",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "koelectra": "/koelectra"
        }
    }


@app.on_event("startup")
async def startup_event():
    """서비스 시작 시 실행"""
    logger.info("Transformer Service v1.0.0 시작됨")
    logger.info("koELECTRA 감성분석 서비스 준비 중...")
    
    # 서비스 초기화 (모델 로딩)
    try:
        from app.koelectra.koeletra_service import get_koelectra_service
        service = get_koelectra_service()
        logger.info("koELECTRA 모델 로딩 완료")
    except Exception as e:
        logger.error(f"koELECTRA 모델 로딩 실패: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """서비스 종료 시 실행"""
    logger.info("Transformer Service 종료됨")


