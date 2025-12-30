# SamsungReport 클래스 - 자연어처리 파이프라인 가이드

## 📋 개요

`SamsungReport` 클래스는 삼성전자 지속가능경영보고서(`kr-Report_2018.txt`)를 분석하여 워드클라우드를 생성하는 자연어처리(NLP) 파이프라인을 구현합니다.

---

## 🔄 자연어처리 파이프라인 흐름도

```
원본 텍스트 파일
    ↓
[1단계] 텍스트 읽기 (read_file)
    ↓
[2단계] 한글 추출 (extract_hangeul) - 텍스트 정제
    ↓
[3단계] 토큰화 (change_token) - 단어 분리
    ↓
[4단계] 명사 추출 (extract_noun) - 형태소 분석 & 품사 태깅
    ↓
[5단계] 불용어 제거 (remove_stopword) - 노이즈 제거
    ↓
[6단계] 빈도 분석 (find_freq) - 통계 분석
    ↓
[7단계] 워드클라우드 생성 (draw_wordcloud) - 시각화
```

---

## 📚 각 메서드 상세 설명

### 1️⃣ `__init__()` - 초기화 단계

**역할**: 자연어처리에 필요한 도구들을 준비합니다.

```python
def __init__(self):
    # NLTK 데이터 다운로드 (word_tokenize 사용을 위해 필요)
    nltk.download('punkt', quiet=True)
    nltk.download('punkt_tab', quiet=True)
    
    self.okt = Okt()  # KoNLPy의 Open Korean Text 형태소 분석기
```

**NLP 개념**:
- **NLTK 데이터**: 영어 토큰화에 필요한 사전 데이터
- **Okt (Open Korean Text)**: 한국어 형태소 분석기 (KoNLPy 라이브러리)
  - 형태소 분석: 단어를 의미 있는 최소 단위로 분해
  - 예: "삼성전자" → "삼성" + "전자"

---

### 2️⃣ `read_file()` - 텍스트 읽기

**역할**: 원본 텍스트 파일을 읽어옵니다.

```python
def read_file(self):
    fname = data_dir / "kr-Report_2018.txt"
    with open(fname, 'r', encoding='utf-8') as f:
        text = f.read()
    return text
```

**NLP 개념**:
- **텍스트 수집 (Text Collection)**: 분석할 원본 데이터를 가져오는 단계
- 입력: 텍스트 파일
- 출력: 전체 텍스트 문자열

**예시**:
```
입력: "삼성전자는 지속가능경영을 추구합니다..."
```

---

### 3️⃣ `extract_hangeul()` - 텍스트 정제 (Text Cleaning)

**역할**: 한글과 공백만 남기고 나머지 문자를 제거합니다.

```python
def extract_hangeul(self, text: str):
    temp = text.replace('\n', '')  # 줄바꿈 제거
    tokenizer = re.compile(r'[^ ㄱ-힣]+')  # 한글과 공백만 허용
    return tokenizer.sub('', temp)  # 정규식으로 필터링
```

**NLP 개념**:
- **텍스트 정제 (Text Cleaning)**: 분석에 불필요한 문자 제거
- **정규식 (Regex)**: `[^ ㄱ-힣]+` = 한글(ㄱ-힣)과 공백( )을 제외한 모든 문자

**예시**:
```
입력: "삼성전자(Samsung)는 2023년에..."
출력: "삼성전자는 년에"
```

---

### 4️⃣ `change_token()` - 토큰화 (Tokenization)

**역할**: 텍스트를 단어 단위로 분리합니다.

```python
def change_token(self, texts):
    return word_tokenize(texts)  # NLTK의 단어 토큰화
```

**NLP 개념**:
- **토큰화 (Tokenization)**: 텍스트를 의미 있는 단위(토큰)로 분리
- **word_tokenize**: NLTK의 영어 단어 토큰화 함수
  - 공백과 구두점을 기준으로 단어 분리

**예시**:
```
입력: "삼성전자는 지속가능경영을 추구합니다"
출력: ["삼성전자는", "지속가능경영을", "추구합니다"]
```

---

### 5️⃣ `extract_noun()` - 형태소 분석 & 명사 추출

**역할**: 각 토큰을 형태소 분석하여 명사만 추출합니다.

```python
def extract_noun(self):
    tokens = self.change_token(self.extract_hangeul(self.read_file()))
    for i in tokens:
        pos = self.okt.pos(i)  # 형태소 분석 + 품사 태깅
        temp = [j[0] for j in pos if j[1] == 'Noun']  # 명사만 필터링
        if len(''.join(temp)) > 1:  # 1글자 이상만
            noun_tokens.append(''.join(temp))
    return ' '.join(noun_tokens)
```

**NLP 개념**:
- **형태소 분석 (Morphological Analysis)**: 단어를 형태소로 분해
- **품사 태깅 (POS Tagging)**: 각 형태소에 품사 정보 부여
- **명사 추출**: 의미 있는 핵심 단어만 추출

**예시**:
```
입력: "삼성전자는 지속가능경영을 추구합니다"
↓ 형태소 분석
[("삼성전자", "Noun"), ("는", "Josa"), ("지속가능경영", "Noun"), ("을", "Josa"), ...]
↓ 명사만 필터링
["삼성전자", "지속가능경영"]
```

**Okt.pos() 결과 예시**:
```python
okt.pos("삼성전자는")
# [("삼성전자", "Noun"), ("는", "Josa")]
```

---

### 6️⃣ `read_stopword()` - 불용어 사전 로드

**역할**: 불용어(Stopwords) 목록을 읽어옵니다.

```python
def read_stopword(self):
    stopwords_text = f.read()  # 파일 읽기
    stopwords_list = stopwords_text.split()  # 공백으로 분리
    stopwords_set = set(word.strip() for word in stopwords_list if word.strip())
    return stopwords_set
```

**NLP 개념**:
- **불용어 (Stopwords)**: 분석에 의미가 없는 단어들
  - 예: "가능보고서", "대규모", "시대", "최고" 등
- **Set 자료구조**: 빠른 검색을 위해 사용 (O(1) 시간 복잡도)

**예시**:
```
불용어 목록: {"가능보고서", "대규모", "시대", "최고", ...}
```

---

### 7️⃣ `remove_stopword()` - 불용어 제거

**역할**: 명사 토큰에서 불용어를 제거합니다.

```python
def remove_stopword(self):
    texts = self.extract_noun()  # 명사 추출
    tokens = self.change_token(texts)  # 토큰화
    stopwords = self.read_stopword()  # 불용어 로드
    
    # 불용어가 아닌 단어만 필터링
    texts = [text for text in tokens if text not in stopwords]
    return texts
```

**NLP 개념**:
- **노이즈 제거 (Noise Removal)**: 분석에 방해되는 단어 제거
- **필터링 (Filtering)**: 조건에 맞는 데이터만 선택

**예시**:
```
입력: ["삼성전자", "가능보고서", "지속가능경영", "대규모", "환경보호"]
불용어: {"가능보고서", "대규모"}
출력: ["삼성전자", "지속가능경영", "환경보호"]
```

---

### 8️⃣ `find_freq()` - 빈도 분석 (Frequency Analysis)

**역할**: 단어의 출현 빈도를 계산하고 정렬합니다.

```python
def find_freq(self):
    texts = self.remove_stopword()  # 전처리된 단어 리스트
    freqtxt = pd.Series(dict(FreqDist(texts))).sort_values(ascending=False)
    return freqtxt
```

**NLP 개념**:
- **빈도 분석 (Frequency Analysis)**: 단어 출현 횟수 계산
- **FreqDist**: NLTK의 빈도 분포 클래스
- **정렬**: 빈도가 높은 순서대로 정렬

**예시**:
```
입력: ["환경", "환경", "보호", "환경", "보호", "경영"]
출력:
환경    3
보호    2
경영    1
```

---

### 9️⃣ `draw_wordcloud()` - 워드클라우드 생성 (시각화)

**역할**: 단어 빈도를 시각적으로 표현한 워드클라우드를 생성합니다.

```python
def draw_wordcloud(self, filename: str = None, save_path: str = None, show: bool = True):
    texts = self.remove_stopword()  # 전처리된 단어 리스트
    
    # 한글 폰트 설정
    font_path = "/app/app/nlp/data/D2Coding.ttf"
    
    # WordCloud 생성
    wcloud = WordCloud(
        width=1000,
        height=600,
        font_path=font_path  # 한글 폰트
    ).generate(" ".join(texts))
    
    # 이미지 저장
    wcloud.to_file(str(filepath))
```

**NLP 개념**:
- **워드클라우드 (Word Cloud)**: 단어 빈도를 시각화
  - 빈도가 높을수록 큰 글씨로 표시
  - 색상과 위치는 랜덤 배치
- **텍스트 시각화**: 데이터를 직관적으로 이해하기 위한 방법

**특징**:
- 한글 폰트 지원 (D2Coding.ttf)
- 자동 파일명 생성 (타임스탬프)
- PNG 형식으로 저장

---

## 🔗 전체 파이프라인 실행 순서

### `text_process()` - 전체 프로세스 실행

```python
def text_process(self):
    self.find_freq()      # 빈도 분석
    self.draw_wordcloud() # 워드클라우드 생성
    return {'전처리 결과': '완료'}
```

**실행 흐름**:
1. `read_file()` → 원본 텍스트 읽기
2. `extract_hangeul()` → 한글만 추출
3. `change_token()` → 토큰화
4. `extract_noun()` → 명사 추출
5. `remove_stopword()` → 불용어 제거
6. `find_freq()` → 빈도 분석
7. `draw_wordcloud()` → 워드클라우드 생성

---

## 📊 사용된 NLP 라이브러리

### 1. **NLTK (Natural Language Toolkit)**
- `word_tokenize`: 영어 단어 토큰화
- `FreqDist`: 빈도 분포 계산

### 2. **KoNLPy (Korean Natural Language Processing)**
- `Okt`: 한국어 형태소 분석기
  - `pos()`: 형태소 분석 + 품사 태깅

### 3. **WordCloud**
- 텍스트 시각화 라이브러리
- 한글 폰트 지원

---

## 💡 핵심 NLP 개념 정리

| 단계 | NLP 용어 | 설명 |
|------|---------|------|
| 텍스트 읽기 | Text Collection | 원본 데이터 수집 |
| 한글 추출 | Text Cleaning | 불필요한 문자 제거 |
| 토큰화 | Tokenization | 텍스트를 단어 단위로 분리 |
| 형태소 분석 | Morphological Analysis | 단어를 형태소로 분해 |
| 품사 태깅 | POS Tagging | 각 형태소에 품사 부여 |
| 명사 추출 | Feature Extraction | 의미 있는 단어만 선택 |
| 불용어 제거 | Stopword Removal | 노이즈 제거 |
| 빈도 분석 | Frequency Analysis | 단어 출현 횟수 계산 |
| 시각화 | Visualization | 데이터를 그래프로 표현 |

---

## 🎯 실제 사용 예시

```python
# 1. 인스턴스 생성
report = SamsungReport()

# 2. 전체 프로세스 실행
result = report.text_process()

# 3. 개별 단계 실행
texts = report.remove_stopword()  # 전처리된 단어 리스트
freq = report.find_freq()         # 빈도 분석 결과
filepath = report.draw_wordcloud() # 워드클라우드 생성
```

---

## 📝 요약

`SamsungReport` 클래스는 **전형적인 한국어 텍스트 분석 파이프라인**을 구현합니다:

1. **텍스트 정제** → 한글만 추출
2. **토큰화** → 단어 단위로 분리
3. **형태소 분석** → 명사 추출
4. **불용어 제거** → 노이즈 제거
5. **빈도 분석** → 통계 계산
6. **시각화** → 워드클라우드 생성

이 파이프라인을 통해 대용량 텍스트에서 **핵심 키워드**를 추출하고 **시각적으로 표현**할 수 있습니다.

