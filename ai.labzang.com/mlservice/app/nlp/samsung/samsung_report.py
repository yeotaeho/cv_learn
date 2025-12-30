# ************
# NLTK 자연어 처리 패키지
# ************
"""
https://datascienceschool.net/view-notebook/118731eec74b4ad3bdd2f89bab077e1b/
NLTK(Natural Language Toolkit) 패키지는 
교육용으로 개발된 자연어 처리 및 문서 분석용 파이썬 패키지다. 
다양한 기능 및 예제를 가지고 있으며 실무 및 연구에서도 많이 사용된다.
NLTK 패키지가 제공하는 주요 기능은 다음과 같다.
말뭉치
토큰 생성
형태소 분석
품사 태깅
"""

import pandas as pd
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize, RegexpTokenizer
from nltk.stem import PorterStemmer, LancasterStemmer, WordNetLemmatizer
from nltk.tag import pos_tag, untag
from nltk import Text, FreqDist
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import os
from pathlib import Path
from datetime import datetime
from konlpy.tag import Okt
import logging
import re

logger = logging.getLogger(__name__)

class SamsungReport:
    


    """
    삼성전자 리포트 분석 서비스 클래스
    """
    
    def __init__(self):
        # NLTK 데이터 다운로드 (word_tokenize 사용을 위해 필요)
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('punkt_tab', quiet=True)
        except Exception as e:
            logger.warning(f"NLTK 데이터 다운로드 중 경고: {str(e)}")
        
        self.okt = Okt()
        
    def text_process(self):
        self.find_freq()
        self.draw_wordcloud()
        return {
            '전처리 결과' : '완료',
            'freq_txt' : freq_txt,
        }

    def read_file(self):
        self.okt.pos("삼성전자 글로벌센터 전자사업부부" , stem=True)
        # 현재 파일의 위치를 기준으로 data 폴더 찾기
        current_file = Path(__file__).resolve()
        data_dir = current_file.parent.parent / "data"
        fname = data_dir / "kr-Report_2018.txt"
        with open(fname, 'r', encoding='utf-8') as f:
            text = f.read()
        return text

    def extract_hangeul(self, text:str):
        temp = text.replace('\n', '')
        tokenizer = re.compile(r'[^ ㄱ-힣]+')
        return tokenizer.sub('', temp)

    def change_token(self, texts):
        return word_tokenize(texts)

    def extract_noun(self):
        # 삼성전자의 스마트폰은 -> 삼성전자 스마트폰
        noun_tokens = []
        tokens = self.change_token(self.extract_hangeul(self.read_file()))
        for i in tokens:
            pos = self.okt.pos(i)
            temp = [j[0] for j in pos if j[1] == 'Noun']
            if len(''.join(temp)) > 1 :
                noun_tokens.append(''.join(temp))
        texts = ' '.join(noun_tokens)
        logger.info(texts[:100])
        return texts

    def read_stopword(self):
        self.okt.pos("삼성전자 글로벌센터 전자사업부", stem=True)
        # 현재 파일의 위치를 기준으로 data 폴더 찾기
        current_file = Path(__file__).resolve()
        data_dir = current_file.parent.parent / "data"
        fname = data_dir / "stopwords.txt"
        with open(fname, 'r', encoding='utf-8') as f:
            stopwords_text = f.read()
        
        # stopwords를 공백으로 분리하여 리스트로 변환 (정확한 단어 매칭을 위해)
        stopwords_list = stopwords_text.split()
        # 빈 문자열 제거 및 중복 제거
        stopwords_set = set(word.strip() for word in stopwords_list if word.strip())
        logger.info(f"불용어 개수: {len(stopwords_set)}")
        return stopwords_set

    def remove_stopword(self):
        texts = self.extract_noun()
        tokens = self.change_token(texts)
        # print('------- 1 명사 -------')
        # print(texts[:30])
        stopwords = self.read_stopword()
        # print('------- 2 스톱 -------')
        # print(list(stopwords)[:30])
        # print('------- 3 필터 -------')
        # 정확한 단어 매칭을 위해 set을 사용
        texts = [text for text in tokens
                 if text not in stopwords]
        # print(texts[:30])
        return texts

    def find_freq(self):
        texts = self.remove_stopword()
        freqtxt = pd.Series(dict(FreqDist(texts))).sort_values(ascending=False)
        logger.info(freqtxt[:30])
        return freqtxt

    def draw_wordcloud(self, filename: str = None, save_path: str = None, show: bool = True):
        """
        워드클라우드 생성 및 저장
        
        Args:
            filename: 저장할 파일명 (기본값: None, 자동 생성)
            save_path: 저장할 폴더 경로 (기본값: None, app/nlp/save 사용)
            show: 그래프 표시 여부
            
        Returns:
            저장된 파일 경로
        """
        texts = self.remove_stopword()
        
        # 현재 파일의 위치를 기준으로 경로 설정
        current_file = Path(__file__).resolve()
        data_dir = current_file.parent.parent / "data"
        save_dir = current_file.parent.parent / "save" if save_path is None else Path(save_path)
        
        # 한글 폰트 경로 설정 (프로젝트 내 data 폴더의 D2Coding.ttf 우선 사용)
        font_path = None
        d2coding_font = data_dir / "D2Coding.ttf"
        
        # 폰트 경로 우선순위: 1) 프로젝트 내 D2Coding.ttf, 2) 시스템 폰트
        possible_font_paths = [
            str(d2coding_font),  # 프로젝트 내 D2Coding.ttf 우선
            "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
            "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf",
            "/usr/share/fonts/truetype/nanum/NanumSquareR.ttf",
        ]
        
        for path in possible_font_paths:
            if os.path.exists(path):
                font_path = path
                logger.info(f"한글 폰트 사용: {font_path}")
                break
        
        if font_path is None:
            logger.warning("한글 폰트를 찾을 수 없습니다. 기본 폰트를 사용합니다.")
        
        # WordCloud 생성 (한글 폰트 지정)
        wcloud = WordCloud(
            width=1000,
            height=600,
            relative_scaling=0.2,
            background_color='white',
            font_path=font_path  # 한글 폰트 경로 추가
        ).generate(" ".join(texts))
        
        # 저장 경로는 이미 위에서 설정됨 (save_dir)
        
        # save 폴더가 없으면 생성
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # 파일명 생성
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"samsung_wordcloud_{timestamp}.png"
        elif not filename.endswith('.png'):
            filename = f"{filename}.png"
        
        # 전체 파일 경로
        filepath = save_dir / filename
        
        # 이미지 저장
        wcloud.to_file(str(filepath))
        logger.info(f"워드클라우드가 저장되었습니다: {filepath}")
        
        if show:
            plt.figure(figsize=(12, 12))
            plt.imshow(wcloud, interpolation='bilinear')
            plt.axis('off')
            plt.show()
        
        return str(filepath)