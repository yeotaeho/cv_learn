"""
koELECTRA 감성분석 서비스
로컬 모델을 사용하여 한국어 텍스트의 감성(긍정/부정)을 분석합니다.
"""
import torch
from pathlib import Path
from typing import Dict, Optional
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    ElectraForSequenceClassification
)
from loguru import logger


class KoElectraSentimentService:
    """
    koELECTRA 모델을 사용한 감성분석 서비스 (Singleton 패턴)
    """
    _instance = None
    _model = None
    _tokenizer = None
    _device = None
    _is_initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._is_initialized:
            self._initialize()
            self.__class__._is_initialized = True

    def _initialize(self):
        """모델 및 토크나이저 초기화"""
        try:
            # GPU 사용 가능 여부 확인
            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            logger.info(f"사용 디바이스: {self._device}")

            # 모델 경로 설정
            current_file = Path(__file__).resolve()
            model_dir = current_file.parent / "koelectra_model"
            
            if not model_dir.exists():
                raise FileNotFoundError(f"모델 디렉토리를 찾을 수 없습니다: {model_dir}")

            logger.info(f"모델 로딩 시작: {model_dir}")

            # 토크나이저 로드
            self._tokenizer = AutoTokenizer.from_pretrained(
                str(model_dir),
                local_files_only=True
            )
            logger.info("토크나이저 로드 완료")

            # 모델 로드 시도 (ElectraForSequenceClassification)
            try:
                self._model = ElectraForSequenceClassification.from_pretrained(
                    str(model_dir),
                    local_files_only=True
                )
                logger.info("ElectraForSequenceClassification 모델 로드 완료")
            except Exception as e:
                logger.warning(f"ElectraForSequenceClassification 로드 실패: {e}")
                # 대안: AutoModelForSequenceClassification 시도
                try:
                    self._model = AutoModelForSequenceClassification.from_pretrained(
                        str(model_dir),
                        local_files_only=True
                    )
                    logger.info("AutoModelForSequenceClassification 모델 로드 완료")
                except Exception as e2:
                    logger.error(f"모델 로드 실패: {e2}")
                    raise

            # 모델을 디바이스로 이동 및 평가 모드 설정
            self._model.to(self._device)
            self._model.eval()
            logger.info(f"모델을 {self._device}로 이동 완료")

            # 모델 출력 클래스 수 확인
            num_labels = self._model.config.num_labels
            logger.info(f"모델 출력 클래스 수: {num_labels}")

        except Exception as e:
            logger.error(f"모델 초기화 실패: {e}")
            raise

    def analyze_sentiment(self, text: str) -> Dict:
        """
        텍스트의 감성을 분석합니다.

        Args:
            text: 분석할 텍스트 (한국어)

        Returns:
            {
                "sentiment": "긍정" 또는 "부정",
                "confidence": float (0.0 ~ 1.0),
                "positive_score": float,
                "negative_score": float,
                "original_text": str
            }
        """
        if not text or len(text.strip()) == 0:
            raise ValueError("텍스트가 비어있습니다.")

        if self._model is None or self._tokenizer is None:
            raise RuntimeError("모델이 초기화되지 않았습니다. 서비스를 재시작해주세요.")

        try:
            # 텍스트 전처리
            cleaned_text = text.strip()

            # 토큰화
            inputs = self._tokenizer(
                cleaned_text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True,
                add_special_tokens=True
            ).to(self._device)

            # 추론 실행
            with torch.no_grad():
                outputs = self._model(**inputs)
                logits = outputs.logits

            # 확률 계산
            probabilities = torch.softmax(logits, dim=-1)
            probs = probabilities[0].cpu().numpy()

            # 결과 해석
            # 일반적으로 [부정, 긍정] 순서이지만, 모델에 따라 다를 수 있음
            if len(probs) == 2:
                negative_score = float(probs[0])
                positive_score = float(probs[1])
            else:
                # 클래스가 2개가 아닌 경우, 첫 번째를 부정으로 가정
                negative_score = float(probs[0])
                positive_score = float(sum(probs[1:])) if len(probs) > 1 else 0.0

            # 감성 판단
            if positive_score > negative_score:
                sentiment = "긍정"
                confidence = positive_score
            else:
                sentiment = "부정"
                confidence = negative_score

            result = {
                "sentiment": sentiment,
                "confidence": round(confidence, 4),
                "positive_score": round(positive_score, 4),
                "negative_score": round(negative_score, 4),
                "original_text": text
            }

            logger.debug(f"감성분석 결과: {result}")
            return result

        except Exception as e:
            logger.error(f"감성분석 중 오류 발생: {e}")
            raise

    def batch_analyze(self, texts: list[str]) -> list[Dict]:
        """
        여러 텍스트를 배치로 감성 분석합니다.

        Args:
            texts: 분석할 텍스트 리스트

        Returns:
            감성분석 결과 리스트
        """
        results = []
        for text in texts:
            try:
                result = self.analyze_sentiment(text)
                results.append(result)
            except Exception as e:
                logger.error(f"텍스트 분석 실패: {text[:50]}... 오류: {e}")
                results.append({
                    "sentiment": "오류",
                    "confidence": 0.0,
                    "positive_score": 0.0,
                    "negative_score": 0.0,
                    "original_text": text,
                    "error": str(e)
                })
        return results


# Singleton 인스턴스 생성 함수
def get_koelectra_service() -> KoElectraSentimentService:
    """koELECTRA 서비스 인스턴스를 반환합니다."""
    return KoElectraSentimentService()


