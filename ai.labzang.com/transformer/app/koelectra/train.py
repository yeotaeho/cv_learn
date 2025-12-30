"""
koELECTRA 모델 감성분석 Fine-tuning 스크립트
영화 리뷰 데이터를 사용하여 모델을 훈련합니다.
"""
import json
import os
import torch
from pathlib import Path
from typing import List, Dict, Tuple
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    ElectraForSequenceClassification,
    TrainingArguments,
    Trainer,
    EarlyStoppingCallback
)
from sklearn.model_selection import train_test_split
from loguru import logger
import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support


class MovieReviewDataset(Dataset):
    """영화 리뷰 데이터셋"""
    
    def __init__(self, texts: List[str], labels: List[int], tokenizer, max_length: int = 512):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length
    
    def __len__(self):
        return len(self.texts)
    
    def __getitem__(self, idx):
        text = str(self.texts[idx])
        label = self.labels[idx]
        
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding='max_length',
            max_length=self.max_length,
            return_tensors='pt'
        )
        
        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'labels': torch.tensor(label, dtype=torch.long)
        }


def load_data(data_dir: Path) -> Tuple[List[str], List[int]]:
    """
    JSON 파일들에서 리뷰 데이터를 로드합니다.
    
    Args:
        data_dir: 데이터 디렉토리 경로
        
    Returns:
        (texts, labels): 리뷰 텍스트 리스트와 레이블 리스트
    """
    texts = []
    labels = []
    
    json_files = sorted(data_dir.glob("*.json"))
    logger.info(f"총 {len(json_files)}개의 JSON 파일 발견")
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            for item in data:
                review = item.get('review', '').strip()
                rating = item.get('rating', '')
                
                if not review or not rating:
                    continue
                
                try:
                    rating_num = int(rating)
                except (ValueError, TypeError):
                    continue
                
                # 평점 기반 레이블 생성
                # rating >= 7: 긍정 (1), rating < 7: 부정 (0)
                label = 1 if rating_num >= 7 else 0
                
                texts.append(review)
                labels.append(label)
                
        except Exception as e:
            logger.warning(f"파일 {json_file.name} 로드 실패: {e}")
            continue
    
    logger.info(f"총 {len(texts)}개의 리뷰 데이터 로드 완료")
    logger.info(f"긍정: {sum(labels)}, 부정: {len(labels) - sum(labels)}")
    
    return texts, labels


def compute_metrics(eval_pred):
    """평가 메트릭 계산"""
    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=1)
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, average='weighted'
    )
    accuracy = accuracy_score(labels, predictions)
    
    return {
        'accuracy': accuracy,
        'f1': f1,
        'precision': precision,
        'recall': recall
    }


def train_model(
    model_dir: Path,
    data_dir: Path,
    output_dir: Path,
    epochs: int = 5,
    batch_size: int = 16,
    learning_rate: float = 2e-5,
    max_length: int = 512
):
    """
    koELECTRA 모델을 Fine-tuning합니다.
    
    Args:
        model_dir: 사전 훈련된 모델 디렉토리
        data_dir: 훈련 데이터 디렉토리
        output_dir: 훈련된 모델 저장 디렉토리
        epochs: 훈련 에포크 수
        batch_size: 배치 크기
        learning_rate: 학습률
        max_length: 최대 시퀀스 길이
    """
    # 디바이스 설정
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"사용 디바이스: {device}")
    
    # 토크나이저 로드
    logger.info("토크나이저 로딩 중...")
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    
    # 데이터 로드
    logger.info("데이터 로딩 중...")
    texts, labels = load_data(data_dir)
    
    if len(texts) == 0:
        raise ValueError("로드된 데이터가 없습니다.")
    
    # 학습/검증 데이터 분할 (8:2)
    train_texts, val_texts, train_labels, val_labels = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )
    
    logger.info(f"학습 데이터: {len(train_texts)}개")
    logger.info(f"검증 데이터: {len(val_texts)}개")
    
    # 데이터셋 생성
    train_dataset = MovieReviewDataset(train_texts, train_labels, tokenizer, max_length)
    val_dataset = MovieReviewDataset(val_texts, val_labels, tokenizer, max_length)
    
    # 모델 로드 및 설정
    logger.info("모델 로딩 중...")
    try:
        # ElectraForSequenceClassification으로 변환
        model = ElectraForSequenceClassification.from_pretrained(
            str(model_dir),
            num_labels=2,  # 긍정/부정 2개 클래스
            local_files_only=True
        )
        logger.info("ElectraForSequenceClassification 모델 로드 완료")
    except Exception as e:
        logger.error(f"모델 로드 실패: {e}")
        raise
    
    model.to(device)
    
    # 훈련 인자 설정
    training_args = TrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        learning_rate=learning_rate,
        weight_decay=0.01,
        logging_dir=str(output_dir / "logs"),
        logging_steps=100,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        greater_is_better=True,
        fp16=torch.cuda.is_available(),  # GPU 사용 시 FP16 활성화
        dataloader_num_workers=0,
        report_to="none"
    )
    
    # Trainer 생성
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)]
    )
    
    # 훈련 시작
    logger.info("훈련 시작...")
    trainer.train()
    
    # 최종 평가
    logger.info("최종 평가 중...")
    eval_results = trainer.evaluate()
    logger.info(f"최종 평가 결과: {eval_results}")
    
    # 모델 저장
    logger.info(f"모델 저장 중: {output_dir}")
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    
    logger.info("훈련 완료!")
    return model, tokenizer


if __name__ == "__main__":
    # 경로 설정
    current_file = Path(__file__).resolve()
    base_dir = current_file.parent
    model_dir = base_dir / "koelectra_model"
    data_dir = base_dir / "data"
    output_dir = base_dir / "trained_model"
    
    # 출력 디렉토리 생성
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 훈련 실행
    try:
        train_model(
            model_dir=model_dir,
            data_dir=data_dir,
            output_dir=output_dir,
            epochs=5,
            batch_size=16,
            learning_rate=2e-5,
            max_length=512
        )
    except Exception as e:
        logger.error(f"훈련 중 오류 발생: {e}")
        raise

