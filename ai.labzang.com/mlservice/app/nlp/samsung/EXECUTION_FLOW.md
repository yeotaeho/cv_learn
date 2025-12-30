# SamsungReport 실행 순서 상세 분석

## 📊 실제 실행 흐름도

```
[1단계] 코퍼스 읽기
    ↓
    read_file()
    → kr-Report_2018.txt 파일 읽기
    ↓
[2단계] 텍스트 정제 (Text Cleaning)
    ↓
    extract_hangeul()
    → 한글과 공백만 남기고 나머지 제거
    → 줄바꿈(\n) 제거
    ↓
[3단계] 토큰화 (Tokenization)
    ↓
    change_token()
    → 공백 기준으로 단어 단위로 분리
    ↓
[4단계] 형태소 분석 & 명사 추출 (정규화 역할)
    ↓
    extract_noun()
    → 각 토큰을 형태소 분석 (okt.pos())
    → 명사만 추출
    → 조사, 어미 제거 (정규화 효과)
    ↓
[5단계] 불용어 제거 (Stopword Removal)
    ↓
    remove_stopword()
    → stopwords.txt의 단어들 제거
    ↓
[6단계] 빈도 분석 (Frequency Analysis)
    ↓
    find_freq()
    → 단어 출현 횟수 계산
    → 빈도순 정렬
    ↓
[7단계] 워드클라우드 생성 (Visualization)
    ↓
    draw_wordcloud()
    → 단어 빈도를 이미지로 시각화
    → PNG 파일로 저장
```

---

## 🔍 단계별 상세 분석

### 1️⃣ 코퍼스 읽기 (`read_file()`)

**입력**: `kr-Report_2018.txt` 파일
**출력**: 전체 텍스트 문자열

```python
def read_file(self):
    fname = data_dir / "kr-Report_2018.txt"
    with open(fname, 'r', encoding='utf-8') as f:
        text = f.read()
    return text
```

**예시**:
```
입력: "삼성전자\n지속가능경영보고서\n2018\n..."
출력: "삼성전자\n지속가능경영보고서\n2018\n..."
```

---

### 2️⃣ 텍스트 정제 (`extract_hangeul()`)

**역할**: 한글과 공백만 남기고 나머지 문자 제거

```python
def extract_hangeul(self, text: str):
    temp = text.replace('\n', '')  # 줄바꿈 제거
    tokenizer = re.compile(r'[^ ㄱ-힣]+')  # 한글과 공백만 허용
    return tokenizer.sub('', temp)  # 정규식으로 필터링
```

**예시**:
```
입력: "삼성전자\n지속가능경영보고서\n2018\nINSPIRE THE WORLD"
출력: "삼성전자지속가능경영보고서"
```

**제거되는 것**:
- 영문자 (INSPIRE, THE, WORLD 등)
- 숫자 (2018 등)
- 특수문자
- 줄바꿈 문자

---

### 3️⃣ 토큰화 (`change_token()`)

**역할**: 텍스트를 단어 단위로 분리

```python
def change_token(self, texts):
    return word_tokenize(texts)  # NLTK의 단어 토큰화
```

**예시**:
```
입력: "삼성전자 지속가능경영보고서 환경보호"
출력: ["삼성전자", "지속가능경영보고서", "환경보호"]
```

**주의**: 
- 이 단계에서는 아직 형태소 분석이 안 된 상태
- "삼성전자의" 같은 조사가 붙은 단어도 그대로 유지

---

### 4️⃣ 형태소 분석 & 명사 추출 (`extract_noun()`) - **정규화 역할**

**역할**: 각 토큰을 형태소 분석하여 명사만 추출 (정규화 효과)

```python
def extract_noun(self):
    tokens = self.change_token(self.extract_hangeul(self.read_file()))
    for i in tokens:
        pos = self.okt.pos(i)  # 형태소 분석 + 품사 태깅
        temp = [j[0] for j in pos if j[1] == 'Noun']  # 명사만 필터링
        if len(''.join(temp)) > 1:
            noun_tokens.append(''.join(temp))
    return ' '.join(noun_tokens)
```

**예시**:
```
입력 토큰: "삼성전자의"
↓ 형태소 분석 (okt.pos())
[("삼성전자", "Noun"), ("의", "Josa")]
↓ 명사만 추출
"삼성전자"

입력 토큰: "스마트폰은"
↓ 형태소 분석
[("스마트폰", "Noun"), ("은", "Josa")]
↓ 명사만 추출
"스마트폰"
```

**정규화 효과**:
- "삼성전자의" → "삼성전자" (조사 제거)
- "스마트폰은" → "스마트폰" (조사 제거)
- "환경보호를" → "환경보호" (조사 제거)

**이것이 정규화(Normalization)입니다!**
- 같은 의미의 단어를 동일한 형태로 변환
- 조사, 어미 등 문법적 요소 제거

---

### 5️⃣ 불용어 제거 (`remove_stopword()`)

**역할**: 의미 없는 단어 제거

```python
def remove_stopword(self):
    texts = self.extract_noun()  # 명사 추출된 텍스트
    tokens = self.change_token(texts)  # 다시 토큰화
    stopwords = self.read_stopword()  # 불용어 로드
    
    texts = [text for text in tokens if text not in stopwords]
    return texts
```

**예시**:
```
입력: ["삼성전자", "가능보고서", "지속가능경영", "대규모", "환경보호"]
불용어: {"가능보고서", "대규모"}
출력: ["삼성전자", "지속가능경영", "환경보호"]
```

---

### 6️⃣ 빈도 분석 (`find_freq()`)

**역할**: 단어 출현 빈도 계산 및 정렬

```python
def find_freq(self):
    texts = self.remove_stopword()  # 전처리된 단어 리스트
    freqtxt = pd.Series(dict(FreqDist(texts))).sort_values(ascending=False)
    return freqtxt
```

**예시**:
```
입력: ["환경", "환경", "보호", "환경", "보호", "경영"]
출력:
환경    3
보호    2
경영    1
```

---

### 7️⃣ 워드클라우드 생성 (`draw_wordcloud()`)

**역할**: 단어 빈도를 이미지로 시각화

```python
def draw_wordcloud(self):
    texts = self.remove_stopword()  # 전처리된 단어 리스트
    
    wcloud = WordCloud(
        width=1000,
        height=600,
        font_path=font_path  # 한글 폰트
    ).generate(" ".join(texts))
    
    wcloud.to_file(str(filepath))  # PNG 파일로 저장
```

**결과**: `samsung_wordcloud_YYYYMMDD_HHMMSS.png` 파일 생성

---

## ✅ 사용자 질문에 대한 답변

> **질문**: 코퍼스 받아오고 정제→정규화→토큰화 시켜서 마지막은 wordcloud을 통해서 이미지로 보게하는 순인가?

**답변**: 거의 맞습니다! 하지만 순서가 약간 다릅니다:

### 실제 순서:
1. ✅ **코퍼스 받아오기** (`read_file()`)
2. ✅ **정제** (`extract_hangeul()`)
3. ✅ **토큰화** (`change_token()`)
4. ✅ **정규화** (`extract_noun()` - 형태소 분석으로 조사/어미 제거)
5. ✅ **불용어 제거** (`remove_stopword()`)
6. ✅ **빈도 분석** (`find_freq()`)
7. ✅ **워드클라우드 이미지 생성** (`draw_wordcloud()`)

### 차이점:
- **정규화는 토큰화 이후**에 이루어집니다
- 정규화는 `extract_noun()` 메서드에서 **형태소 분석**을 통해 수행됩니다
- 불용어 제거와 빈도 분석 단계가 추가로 있습니다

---

## 📝 전체 실행 흐름 요약

```
kr-Report_2018.txt (원본 코퍼스)
    ↓
[정제] 한글만 추출, 줄바꿈 제거
    ↓
[토큰화] 단어 단위로 분리
    ↓
[정규화] 형태소 분석 → 명사만 추출 (조사/어미 제거)
    ↓
[불용어 제거] 의미 없는 단어 제거
    ↓
[빈도 분석] 단어 출현 횟수 계산
    ↓
[워드클라우드] 이미지로 시각화
    ↓
samsung_wordcloud_*.png (최종 결과)
```

---

## 🎯 핵심 포인트

1. **정규화는 `extract_noun()`에서 수행됩니다**
   - 형태소 분석을 통해 조사, 어미 제거
   - "삼성전자의" → "삼성전자"로 정규화

2. **토큰화는 두 번 수행됩니다**
   - 첫 번째: `extract_noun()` 내부에서 (정규화 전)
   - 두 번째: `remove_stopword()` 내부에서 (정규화 후)

3. **정규화와 불용어 제거는 다른 단계입니다**
   - 정규화: 문법적 요소 제거 (조사, 어미)
   - 불용어 제거: 의미 없는 단어 제거 (가능보고서, 대규모 등)


