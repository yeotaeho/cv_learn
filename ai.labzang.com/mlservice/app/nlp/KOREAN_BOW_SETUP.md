# 한국어 BOW(Bag of Words) 생성 가이드

## 📚 추천 라이브러리

### 1. KoNLPy (이미 requirements.txt에 포함됨)
- **가장 널리 사용되는 한국어 NLP 라이브러리**
- 여러 형태소 분석기 지원:
  - **Okt (Open Korean Text, 이전 Twitter)** ⭐ **추천**: 설치 간단, 속도 빠름
  - **Kkma (꼬꼬마)**: 정확도 높음, 속도 느림
  - **Komoran**: 속도와 정확도 균형
  - **Hannanum**: KAIST 개발
  - **Mecab**: 별도 설치 필요, 속도 빠름

### 2. 추천 조합
- **개발/테스트**: **Okt** (설치 간단, 빠름)
- **프로덕션**: **Komoran** 또는 **Okt** (속도와 정확도 균형)

---

## 🎯 지속적으로 사용할 수 있는 전략

### 전략 1: Docker 컨테이너에 사전 다운로드

**Dockerfile에 추가:**
```dockerfile
# KoNLPy 사전 다운로드 (빌드 시점에 한 번만 실행)
RUN python -c "from konlpy.tag import Okt; okt = Okt(); okt.pos('테스트')"
```

**장점:**
- 컨테이너 빌드 시점에 사전 다운로드
- 첫 실행 시 지연 없음
- 모든 컨테이너에서 동일한 사전 사용

---

### 전략 2: 싱글톤 패턴으로 초기화 시점에 다운로드

**구현 예시:**
```python
# samsung_report.py 또는 별도 모듈
class KoreanTokenizer:
    _instance = None
    _tokenizer = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            # 초기화 시점에 한 번만 다운로드
            from konlpy.tag import Okt
            cls._tokenizer = Okt()
            # 테스트 토큰화로 사전 다운로드 트리거
            cls._tokenizer.pos('초기화')
        return cls._instance
    
    @property
    def tokenizer(self):
        return self._tokenizer
```

**사용 예시:**
```python
tokenizer = KoreanTokenizer()
okt = tokenizer.tokenizer
morphs = okt.morphs("한국어 텍스트")
```

**장점:**
- 애플리케이션 전체에서 하나의 인스턴스만 사용
- 메모리 효율적
- 초기화 시점에 한 번만 다운로드

---

### 전략 3: 서비스 초기화 시점에 다운로드

**nlp_service.py의 __init__에서:**
```python
def __init__(self):
    # KoNLPy 사전 다운로드 (한 번만 실행)
    try:
        from konlpy.tag import Okt
        self.okt = Okt()
        # 테스트 토큰화로 사전 다운로드 트리거
        self.okt.pos('초기화')
        logger.info("KoNLPy Okt 초기화 완료")
    except Exception as e:
        logger.warning(f"KoNLPy 초기화 실패: {e}")
        self.okt = None
```

**장점:**
- 서비스 클래스와 통합
- 간단한 구현
- 에러 처리 가능

---

### 전략 4: 별도 초기화 스크립트

**scripts/download_korean_dict.py:**
```python
"""
한국어 사전 다운로드 스크립트
Docker 빌드 시점 또는 서버 시작 전에 실행
"""
from konlpy.tag import Okt, Komoran, Kkma
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def download_all():
    """모든 형태소 분석기 사전 다운로드"""
    try:
        logger.info("Okt 사전 다운로드 중...")
        okt = Okt()
        okt.pos('테스트')
        logger.info("✓ Okt 사전 다운로드 완료")
    except Exception as e:
        logger.error(f"✗ Okt 사전 다운로드 실패: {e}")
    
    try:
        logger.info("Komoran 사전 다운로드 중...")
        komoran = Komoran()
        komoran.pos('테스트')
        logger.info("✓ Komoran 사전 다운로드 완료")
    except Exception as e:
        logger.error(f"✗ Komoran 사전 다운로드 실패: {e}")
    
    try:
        logger.info("Kkma 사전 다운로드 중...")
        kkma = Kkma()
        kkma.pos('테스트')
        logger.info("✓ Kkma 사전 다운로드 완료")
    except Exception as e:
        logger.error(f"✗ Kkma 사전 다운로드 실패: {e}")
    
    logger.info("모든 사전 다운로드 완료!")

if __name__ == "__main__":
    download_all()
```

**Dockerfile에서 사용:**
```dockerfile
COPY scripts/download_korean_dict.py /app/scripts/
RUN python /app/scripts/download_korean_dict.py
```

**장점:**
- 명시적인 초기화 과정
- 여러 형태소 분석기 한 번에 다운로드
- 로깅으로 진행 상황 확인 가능

---

## 💡 BOW 생성 예시 코드 구조

### 기본 BOW 생성 클래스

```python
from konlpy.tag import Okt
from collections import Counter
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class KoreanBOW:
    """한국어 BOW(Bag of Words) 생성 클래스"""
    
    def __init__(self, tokenizer_type='okt'):
        """
        Args:
            tokenizer_type: 'okt', 'komoran', 'kkma' 중 선택
        """
        self.tokenizer_type = tokenizer_type
        self.tokenizer = self._init_tokenizer()
        self.stopwords = self._load_stopwords()
    
    def _init_tokenizer(self):
        """형태소 분석기 초기화"""
        try:
            if self.tokenizer_type == 'okt':
                from konlpy.tag import Okt
                tokenizer = Okt()
            elif self.tokenizer_type == 'komoran':
                from konlpy.tag import Komoran
                tokenizer = Komoran()
            elif self.tokenizer_type == 'kkma':
                from konlpy.tag import Kkma
                tokenizer = Kkma()
            else:
                raise ValueError(f"지원하지 않는 tokenizer: {self.tokenizer_type}")
            
            # 초기화 테스트로 사전 다운로드 트리거
            tokenizer.pos('초기화')
            logger.info(f"{self.tokenizer_type} 초기화 완료")
            return tokenizer
        except Exception as e:
            logger.error(f"형태소 분석기 초기화 실패: {e}")
            raise
    
    def _load_stopwords(self):
        """불용어 로드"""
        stopwords_path = Path(__file__).parent.parent / "data" / "stopwords.txt"
        stopwords = set()
        
        if stopwords_path.exists():
            with open(stopwords_path, 'r', encoding='utf-8') as f:
                stopwords = set(line.strip() for line in f if line.strip())
            logger.info(f"불용어 {len(stopwords)}개 로드 완료")
        else:
            logger.warning(f"불용어 파일을 찾을 수 없습니다: {stopwords_path}")
        
        # 기본 불용어 추가
        default_stopwords = {'은', '는', '이', '가', '을', '를', '의', '에', '에서', '와', '과', '도', '로', '으로'}
        stopwords.update(default_stopwords)
        
        return stopwords
    
    def create_bow(self, text, use_nouns_only=False):
        """
        BOW 생성
        
        Args:
            text: 분석할 텍스트
            use_nouns_only: 명사만 추출할지 여부
        
        Returns:
            Counter: 단어 빈도 딕셔너리
        """
        if use_nouns_only:
            # 명사만 추출
            if self.tokenizer_type == 'okt':
                words = self.tokenizer.nouns(text)
            else:
                pos_tags = self.tokenizer.pos(text)
                words = [word for word, pos in pos_tags if pos.startswith('N')]
        else:
            # 모든 형태소 추출
            words = self.tokenizer.morphs(text)
        
        # 불용어 제거 및 길이 필터링
        filtered = [
            word for word in words 
            if word not in self.stopwords and len(word) > 1
        ]
        
        # BOW 생성
        bow = Counter(filtered)
        return bow
    
    def create_bow_from_file(self, file_path, use_nouns_only=False):
        """
        파일에서 텍스트를 읽어 BOW 생성
        
        Args:
            file_path: 텍스트 파일 경로
            use_nouns_only: 명사만 추출할지 여부
        
        Returns:
            Counter: 단어 빈도 딕셔너리
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return self.create_bow(text, use_nouns_only=use_nouns_only)
```

### 사용 예시

```python
# 1. 기본 사용
bow_generator = KoreanBOW(tokenizer_type='okt')
text = "한국어 자연어 처리는 매우 흥미롭습니다."
bow = bow_generator.create_bow(text)
print(bow.most_common(10))

# 2. 명사만 추출
bow_nouns = bow_generator.create_bow(text, use_nouns_only=True)
print(bow_nouns.most_common(10))

# 3. 파일에서 BOW 생성
bow_from_file = bow_generator.create_bow_from_file(
    'app/nlp/data/kr-Report_2018.txt',
    use_nouns_only=True
)
print(bow_from_file.most_common(20))
```

---

## 🎯 권장 사항

### 1. Okt 사용 권장
- ✅ 설치 간단 (추가 패키지 불필요)
- ✅ 속도 빠름
- ✅ BOW 생성에 적합
- ✅ 메모리 사용량 적음

### 2. 싱글톤 패턴 사용
- ✅ 서비스 클래스에서 한 번만 초기화
- ✅ 메모리 효율적
- ✅ 일관된 토크나이저 사용

### 3. Docker 빌드 시점에 사전 다운로드
- ✅ 첫 실행 시 지연 없음
- ✅ 컨테이너 재시작 시에도 빠름
- ✅ 프로덕션 환경에 적합

### 4. 불용어 파일 활용
- ✅ `app/nlp/data/stopwords.txt` 활용
- ✅ 도메인별 불용어 추가 가능
- ✅ 유지보수 용이

---

## 📝 통합 예시 (samsung_report.py)

```python
from konlpy.tag import Okt
from collections import Counter
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class SamsungReport:
    """삼성전자 리포트 분석 서비스 클래스"""
    
    _tokenizer_instance = None
    
    def __init__(self):
        self.tokenizer = self._get_tokenizer()
        self.stopwords = self._load_stopwords()
    
    @classmethod
    def _get_tokenizer(cls):
        """싱글톤 패턴으로 토크나이저 반환"""
        if cls._tokenizer_instance is None:
            try:
                okt = Okt()
                # 초기화 테스트로 사전 다운로드
                okt.pos('초기화')
                cls._tokenizer_instance = okt
                logger.info("KoNLPy Okt 초기화 완료")
            except Exception as e:
                logger.error(f"KoNLPy 초기화 실패: {e}")
                raise
        return cls._tokenizer_instance
    
    def _load_stopwords(self):
        """불용어 로드"""
        stopwords_path = Path(__file__).parent.parent / "data" / "stopwords.txt"
        stopwords = set()
        
        if stopwords_path.exists():
            with open(stopwords_path, 'r', encoding='utf-8') as f:
                stopwords = set(line.strip() for line in f if line.strip())
        
        # 기본 불용어 추가
        default_stopwords = {'은', '는', '이', '가', '을', '를', '의', '에', '에서'}
        stopwords.update(default_stopwords)
        
        return stopwords
    
    def create_bow(self, text):
        """BOW 생성"""
        # 명사 추출
        nouns = self.tokenizer.nouns(text)
        
        # 불용어 제거
        filtered = [noun for noun in nouns if noun not in self.stopwords and len(noun) > 1]
        
        # BOW 생성
        bow = Counter(filtered)
        return bow
```

---

## 🔧 설치 및 확인

### 설치 확인
```bash
# Python에서 확인
python -c "from konlpy.tag import Okt; okt = Okt(); print(okt.pos('테스트'))"
```

### 사전 다운로드 확인
```bash
# 사전 위치 확인 (Linux/Mac)
ls ~/.konlpy/tag/

# 사전 위치 확인 (Windows)
# C:\Users\<사용자명>\AppData\Local\Programs\Python\PythonXX\Lib\site-packages\konlpy\java\data
```

---

## 📚 참고 자료

- [KoNLPy 공식 문서](https://konlpy.org/ko/latest/)
- [KoNLPy GitHub](https://github.com/konlpy/konlpy)
- [형태소 분석기 비교](https://konlpy.org/ko/latest/morph/#comparison-between-morpheme-analyzers)

---

## ⚠️ 주의사항

1. **Java 설치 필요**: KoNLPy는 Java가 필요합니다 (JDK 7 이상)
2. **메모리 사용량**: Kkma는 메모리를 많이 사용합니다
3. **속도**: Kkma는 느리지만 정확도가 높습니다
4. **Docker 환경**: Java 설치 및 환경 변수 설정 필요

---

**작성일**: 2025-12-12  
**버전**: 1.0.0


