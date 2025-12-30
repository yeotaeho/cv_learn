# koELECTRA 감성분석 서비스 아키텍처 전략

## 1. 개요

koELECTRA 모델을 활용한 한국어 영화 리뷰 감성분석(긍정/부정) 서비스 아키텍처 설계 문서입니다.

---

## 2. 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                      Client Layer                           │
│  (REST API 클라이언트, 웹 애플리케이션, 모바일 앱)              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Application                        │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  API Router (sentiment_router.py)                   │   │
│  │  - POST /sentiment/analyze                          │   │
│  │  - POST /sentiment/batch                            │   │
│  │  - GET  /sentiment/health                           │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  Service Layer                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  SentimentService (sentiment_service.py)            │   │
│  │  - 텍스트 전처리                                      │   │
│  │  - 모델 예측 실행                                     │   │
│  │  - 결과 후처리                                        │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   Model Layer                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  ModelManager (model_manager.py)                    │   │
│  │  - 모델 로딩 (Singleton)                             │   │
│  │  - 토크나이저 관리                                    │   │
│  │  - 추론 실행                                          │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  HuggingFace Models Cache                           │   │
│  │  - koELECTRA-base-v3-discriminator                  │   │
│  │  - Fine-tuned for Sentiment Analysis                │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                Infrastructure Layer                          │
│  - GPU/CPU 리소스 관리                                       │
│  - 로깅 시스템 (Loguru)                                      │
│  - 모니터링 (Prometheus, 선택사항)                           │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. 디렉토리 구조

```
transformer/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI 애플리케이션 엔트리포인트
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── model_manager.py             # 모델 로딩 및 관리 (Singleton)
│   │   └── model_config.py              # 모델 설정 (경로, 하이퍼파라미터)
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── sentiment_service.py         # 감성분석 비즈니스 로직
│   │   └── text_preprocessor.py         # 텍스트 전처리 유틸리티
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   └── sentiment_router.py          # REST API 엔드포인트
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── request.py                   # 요청 스키마 (Pydantic)
│   │   └── response.py                  # 응답 스키마 (Pydantic)
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py                    # 로깅 설정
│       └── exceptions.py                # 커스텀 예외 처리
│
├── models/                               # 학습된 모델 저장 (선택사항)
│   └── koelectra-sentiment/
│       ├── config.json
│       ├── pytorch_model.bin
│       └── tokenizer_config.json
│
├── tests/
│   ├── __init__.py
│   ├── test_sentiment_service.py
│   └── test_api.py
│
├── Dockerfile                            # Docker 이미지 빌드 설정
├── docker-compose.yml                    # Docker Compose 설정
├── requirements.txt                      # Python 의존성
├── .env.example                          # 환경변수 예시
└── README.md                             # 프로젝트 문서
```

---

## 4. 핵심 컴포넌트 설계

### 4.1 Model Manager (Singleton 패턴)

**목적**: 모델 및 토크나이저를 메모리에 한 번만 로드하여 리소스 효율성 확보

**주요 기능**:
- HuggingFace Hub에서 koELECTRA 모델 다운로드
- 모델을 GPU/CPU에 로드
- 토크나이저 초기화
- 추론 실행

**사용 모델**:
- `monologg/koelectra-base-v3-finetuned-nsmc` (네이버 영화 리뷰 데이터셋으로 학습)
- 또는 직접 Fine-tuning한 모델

**예시 코드 구조**:
```python
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch

class ModelManager:
    _instance = None
    _model = None
    _tokenizer = None
    _device = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        # GPU 사용 가능 여부 확인
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # 모델 및 토크나이저 로드
        model_name = "monologg/koelectra-base-v3-finetuned-nsmc"
        self._tokenizer = AutoTokenizer.from_pretrained(model_name)
        self._model = AutoModelForSequenceClassification.from_pretrained(model_name)
        self._model.to(self._device)
        self._model.eval()  # 추론 모드
    
    def predict(self, text: str) -> dict:
        # 토큰화
        inputs = self._tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True
        ).to(self._device)
        
        # 추론
        with torch.no_grad():
            outputs = self._model(**inputs)
            logits = outputs.logits
            probabilities = torch.softmax(logits, dim=-1)
        
        # 결과 반환
        positive_prob = probabilities[0][1].item()
        negative_prob = probabilities[0][0].item()
        sentiment = "긍정" if positive_prob > negative_prob else "부정"
        
        return {
            "sentiment": sentiment,
            "confidence": max(positive_prob, negative_prob),
            "positive_score": positive_prob,
            "negative_score": negative_prob
        }
```

---

### 4.2 Sentiment Service

**목적**: 비즈니스 로직 처리 (전처리 → 모델 추론 → 후처리)

**주요 기능**:
- 입력 텍스트 검증
- 전처리 (특수문자 처리, 공백 정리)
- 모델 예측 호출
- 결과 포맷팅

**예시 코드 구조**:
```python
from app.models.model_manager import ModelManager
from app.services.text_preprocessor import TextPreprocessor

class SentimentService:
    def __init__(self):
        self.model_manager = ModelManager()
        self.preprocessor = TextPreprocessor()
    
    def analyze(self, text: str) -> dict:
        # 입력 검증
        if not text or len(text.strip()) == 0:
            raise ValueError("텍스트가 비어있습니다.")
        
        # 전처리
        cleaned_text = self.preprocessor.clean(text)
        
        # 모델 예측
        result = self.model_manager.predict(cleaned_text)
        
        # 결과 반환
        return {
            "original_text": text,
            "cleaned_text": cleaned_text,
            "sentiment": result["sentiment"],
            "confidence": result["confidence"],
            "scores": {
                "positive": result["positive_score"],
                "negative": result["negative_score"]
            }
        }
    
    def batch_analyze(self, texts: list[str]) -> list[dict]:
        # 배치 처리
        results = []
        for text in texts:
            try:
                result = self.analyze(text)
                results.append(result)
            except Exception as e:
                results.append({
                    "original_text": text,
                    "error": str(e)
                })
        return results
```

---

### 4.3 Text Preprocessor

**목적**: 입력 텍스트 정제 및 정규화

**주요 기능**:
- HTML 태그 제거
- 특수문자 처리
- 연속된 공백 제거
- 이모지 처리 (선택사항)

**예시 코드 구조**:
```python
import re
from html import unescape

class TextPreprocessor:
    def __init__(self):
        # 정규표현식 패턴 미리 컴파일
        self.html_pattern = re.compile(r'<[^>]+>')
        self.whitespace_pattern = re.compile(r'\s+')
    
    def clean(self, text: str) -> str:
        # HTML 태그 제거
        text = self.html_pattern.sub(' ', text)
        text = unescape(text)
        
        # 연속된 공백을 하나로
        text = self.whitespace_pattern.sub(' ', text)
        
        # 앞뒤 공백 제거
        text = text.strip()
        
        return text
```

---

### 4.4 API Router (FastAPI)

**목적**: REST API 엔드포인트 정의

**주요 엔드포인트**:
1. `POST /sentiment/analyze` - 단일 텍스트 감성분석
2. `POST /sentiment/batch` - 다중 텍스트 배치 처리
3. `GET /sentiment/health` - 서비스 상태 확인

**예시 코드 구조**:
```python
from fastapi import APIRouter, HTTPException
from app.schemas.request import SentimentRequest, BatchSentimentRequest
from app.schemas.response import SentimentResponse, BatchSentimentResponse
from app.services.sentiment_service import SentimentService

router = APIRouter(prefix="/sentiment", tags=["감성분석"])
service = SentimentService()

@router.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """
    단일 텍스트 감성분석
    """
    try:
        result = service.analyze(request.text)
        return SentimentResponse(
            success=True,
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch", response_model=BatchSentimentResponse)
async def batch_analyze_sentiment(request: BatchSentimentRequest):
    """
    다중 텍스트 배치 감성분석
    """
    try:
        results = service.batch_analyze(request.texts)
        return BatchSentimentResponse(
            success=True,
            data=results,
            total=len(results)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """
    서비스 상태 확인
    """
    return {
        "status": "healthy",
        "model": "koELECTRA",
        "service": "sentiment-analysis"
    }
```

---

### 4.5 Pydantic Schemas

**Request Schema**:
```python
from pydantic import BaseModel, Field

class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, description="분석할 텍스트")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "이 영화 정말 재미있고 감동적이었어요!"
            }
        }

class BatchSentimentRequest(BaseModel):
    texts: list[str] = Field(..., min_items=1, max_items=100, description="분석할 텍스트 목록")
    
    class Config:
        json_schema_extra = {
            "example": {
                "texts": [
                    "이 영화 정말 재미있었어요!",
                    "시간 낭비였습니다. 추천하지 않아요."
                ]
            }
        }
```

**Response Schema**:
```python
from pydantic import BaseModel

class SentimentResult(BaseModel):
    original_text: str
    cleaned_text: str
    sentiment: str  # "긍정" 또는 "부정"
    confidence: float
    scores: dict  # {"positive": 0.95, "negative": 0.05}

class SentimentResponse(BaseModel):
    success: bool
    data: SentimentResult

class BatchSentimentResponse(BaseModel):
    success: bool
    data: list[SentimentResult]
    total: int
```

---

## 5. Docker 전략

### 5.1 Dockerfile 설계

**주요 고려사항**:
- PyTorch 및 Transformers 설치
- 모델 캐싱 전략 (빌드 시 vs 런타임)
- GPU 지원 (선택사항)

**Dockerfile 예시**:
```dockerfile
FROM python:3.11-slim

# 작업 디렉토리 설정
WORKDIR /app

# 시스템 패키지 설치
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Python 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 애플리케이션 코드 복사
COPY ./app /app/app

# HuggingFace 모델 캐시 디렉토리 설정
ENV TRANSFORMERS_CACHE=/app/models/cache
RUN mkdir -p $TRANSFORMERS_CACHE

# 모델 사전 다운로드 (빌드 시점에 한 번만 실행)
RUN python -c "from transformers import AutoTokenizer, AutoModelForSequenceClassification; \
    model_name='monologg/koelectra-base-v3-finetuned-nsmc'; \
    AutoTokenizer.from_pretrained(model_name); \
    AutoModelForSequenceClassification.from_pretrained(model_name)"

# 포트 노출
EXPOSE 9020

# 애플리케이션 실행
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9020"]
```

### 5.2 Docker Compose 설정

```yaml
version: '3.8'

services:
  transformer:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: transformer
    ports:
      - "9020:9020"
    environment:
      - TRANSFORMERS_CACHE=/app/models/cache
      - LOG_LEVEL=INFO
    volumes:
      # 모델 캐시 영구 저장 (선택사항)
      - ./models/cache:/app/models/cache
    restart: unless-stopped
    networks:
      - ai_network

networks:
  ai_network:
    external: true
```

---

## 6. 모델 선택 가이드

### 6.1 추천 사전학습 모델

#### Option 1: monologg/koelectra-base-v3-finetuned-nsmc
- **장점**: 네이버 영화 리뷰 데이터셋(NSMC)으로 Fine-tuning됨
- **성능**: 약 90% 정확도
- **용량**: 약 440MB
- **추천**: 빠른 프로토타입 개발

```python
model_name = "monologg/koelectra-base-v3-finetuned-nsmc"
```

#### Option 2: beomi/KcELECTRA-base-v2022
- **장점**: 최신 한국어 코퍼스로 학습
- **성능**: 더 나은 일반화 성능
- **용량**: 약 445MB
- **추천**: 직접 Fine-tuning 시

```python
model_name = "beomi/KcELECTRA-base-v2022"
```

#### Option 3: 직접 Fine-tuning
- **데이터셋**: NSMC, 자체 수집 데이터
- **장점**: 도메인 특화 성능 향상
- **추천**: 프로덕션 환경

---

### 6.2 Fine-tuning 전략 (선택사항)

**데이터셋 준비**:
```python
# NSMC 데이터셋 예시
{
    "text": "이 영화 정말 최고예요!",
    "label": 1  # 0: 부정, 1: 긍정
}
```

**학습 파라미터**:
```python
training_args = {
    "learning_rate": 5e-5,
    "batch_size": 32,
    "num_epochs": 3,
    "warmup_steps": 500,
    "weight_decay": 0.01
}
```

---

## 7. 성능 최적화 전략

### 7.1 모델 최적화

**1. Model Quantization (양자화)**
```python
# 8-bit 양자화로 메모리 사용량 50% 감소
from transformers import AutoModelForSequenceClassification
import torch

model = AutoModelForSequenceClassification.from_pretrained(
    model_name,
    torch_dtype=torch.float16,  # Half precision
    device_map="auto"
)
```

**2. ONNX 변환**
```python
# 추론 속도 2-3배 향상
from optimum.onnxruntime import ORTModelForSequenceClassification

model = ORTModelForSequenceClassification.from_pretrained(
    model_name,
    export=True
)
```

### 7.2 배치 처리

```python
def batch_predict(self, texts: list[str], batch_size: int = 32):
    results = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        # 배치 단위로 처리
        inputs = self._tokenizer(
            batch,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True
        ).to(self._device)
        
        with torch.no_grad():
            outputs = self._model(**inputs)
        
        results.extend(self._process_outputs(outputs))
    
    return results
```

### 7.3 캐싱 전략

```python
from functools import lru_cache

class SentimentService:
    @lru_cache(maxsize=1000)
    def analyze_cached(self, text: str) -> dict:
        # 동일한 텍스트에 대해 캐싱
        return self.analyze(text)
```

---

## 8. 모니터링 및 로깅

### 8.1 로깅 설정

```python
from loguru import logger
import sys

# 로거 설정
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

logger.add(
    "logs/sentiment_{time:YYYY-MM-DD}.log",
    rotation="1 day",
    retention="30 days",
    level="DEBUG"
)
```

### 8.2 메트릭 수집

```python
import time
from prometheus_client import Counter, Histogram

# 요청 카운터
request_counter = Counter(
    'sentiment_requests_total',
    'Total sentiment analysis requests'
)

# 처리 시간 히스토그램
processing_time = Histogram(
    'sentiment_processing_seconds',
    'Time spent processing sentiment'
)

@router.post("/analyze")
async def analyze_sentiment(request: SentimentRequest):
    start_time = time.time()
    request_counter.inc()
    
    try:
        result = service.analyze(request.text)
        return result
    finally:
        processing_time.observe(time.time() - start_time)
```

---

## 9. 보안 고려사항

### 9.1 입력 검증

```python
from fastapi import HTTPException

class SentimentService:
    MAX_LENGTH = 5000  # 최대 텍스트 길이
    
    def validate_input(self, text: str):
        if len(text) > self.MAX_LENGTH:
            raise HTTPException(
                status_code=400,
                detail=f"텍스트 길이는 {self.MAX_LENGTH}자를 초과할 수 없습니다."
            )
        
        # 악성 코드 패턴 검사
        dangerous_patterns = ['<script>', 'javascript:', 'onerror=']
        for pattern in dangerous_patterns:
            if pattern in text.lower():
                raise HTTPException(
                    status_code=400,
                    detail="허용되지 않는 패턴이 포함되어 있습니다."
                )
```

### 9.2 Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/analyze")
@limiter.limit("100/minute")  # 분당 100회 제한
async def analyze_sentiment(request: SentimentRequest):
    return service.analyze(request.text)
```

---

## 10. 배포 전략

### 10.1 개발 환경

```bash
# 로컬 실행
conda activate torch313
cd transformer
uvicorn app.main:app --reload --port 9020
```

### 10.2 스테이징/프로덕션 환경

```bash
# Docker Compose로 실행
docker-compose up -d

# 헬스 체크
curl http://localhost:9020/sentiment/health

# 테스트 요청
curl -X POST "http://localhost:9020/sentiment/analyze" \
  -H "Content-Type: application/json" \
  -d '{"text": "이 영화 정말 재미있었어요!"}'
```

---

## 11. 예상 성능 지표

### 11.1 응답 시간

| 환경 | 단일 요청 | 배치 (10개) | 배치 (100개) |
|------|-----------|-------------|--------------|
| CPU (4코어) | ~50ms | ~200ms | ~1.5s |
| GPU (T4) | ~15ms | ~50ms | ~300ms |

### 11.2 메모리 사용량

| 모델 | GPU VRAM | CPU RAM |
|------|----------|---------|
| koELECTRA-base | ~1.5GB | ~2GB |
| + 배치 처리 | +500MB | +1GB |

### 11.3 동시 처리 능력

- **단일 컨테이너**: 약 100 req/s (CPU)
- **GPU 환경**: 약 300 req/s
- **수평 확장**: 로드밸런서 + 다중 컨테이너

---

## 12. 다음 단계 (확장 기능)

### 12.1 다중 클래스 감성분석
- 긍정/중립/부정 3단계 분류
- 5점 척도 감성 점수

### 12.2 감성 요약
- 긴 텍스트의 감성 분포 분석
- 문장별 감성 변화 추적

### 12.3 다국어 지원
- 영어, 일본어 등 다국어 모델 통합
- 언어 자동 감지

### 12.4 실시간 스트리밍
- WebSocket 지원
- 실시간 감성 분석 대시보드

---

## 13. 참고 자료

### 공식 문서
- HuggingFace Transformers: https://huggingface.co/docs/transformers
- ELECTRA 논문: https://arxiv.org/abs/2003.10555
- FastAPI: https://fastapi.tiangolo.com/

### 추천 모델
- monologg/koelectra-base-v3-finetuned-nsmc
- beomi/KcELECTRA-base-v2022

### 데이터셋
- NSMC (Naver Sentiment Movie Corpus): https://github.com/e9t/nsmc

---

## 14. 요약

이 아키텍처는 다음과 같은 설계 원칙을 따릅니다:

1. **모듈화**: 각 컴포넌트가 명확한 책임을 가짐
2. **효율성**: Singleton 패턴으로 모델을 한 번만 로드
3. **확장성**: 수평 확장 가능한 구조
4. **유지보수성**: 계층화된 아키텍처로 코드 관리 용이
5. **성능**: 배치 처리 및 캐싱으로 최적화
6. **안정성**: 입력 검증 및 에러 핸들링

이 전략을 따라 구현하면 프로덕션 수준의 감성분석 서비스를 구축할 수 있습니다.


