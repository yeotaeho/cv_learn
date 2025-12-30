import shutil
from pathlib import Path
import os

def save_files_to_yolo_folder(files_data: list = None):
    """
    파일들을 yolo 폴더에 저장
    
    Args:
        files_data: 저장할 파일 정보 리스트 (선택사항)
                    각 항목은 {'name': '파일명', 'path': '파일경로'} 형식
    
    Returns:
        bool: 성공 여부
    """
    # 대상 폴더 경로 (현재 스크립트가 있는 폴더)
    current_dir = Path(__file__).parent
    
    try:
        # yolo 폴더가 없으면 생성
        current_dir.mkdir(parents=True, exist_ok=True)
        
        if files_data:
            # 파일 데이터가 제공된 경우
            for file_info in files_data:
                source_path = Path(file_info.get('path', ''))
                target_path = current_dir / file_info.get('name', source_path.name)
                
                if source_path.exists():
                    shutil.copy2(str(source_path), str(target_path))
                    print(f"파일 저장됨: {target_path}")
                else:
                    print(f"경고: 소스 파일을 찾을 수 없습니다: {source_path}")
        
        print(f"yolo 폴더 경로: {current_dir}")
        return True
        
    except Exception as e:
        print(f"오류 발생: {e}")
        return False

def move_image_to_yolo_folder():
    """이미지 파일을 Downloads에서 yolo 폴더로 이동 (기존 함수 유지)"""
    # 소스 파일 경로
    source_path = Path(r"C:\Users\hi\Downloads\06_01_top_tit.jpg")
    
    # 대상 폴더 경로 (현재 스크립트가 있는 폴더)
    current_dir = Path(__file__).parent
    target_path = current_dir / source_path.name
    
    try:
        # 파일 존재 확인
        if not source_path.exists():
            print(f"오류: 소스 파일을 찾을 수 없습니다: {source_path}")
            return False
        
        # 파일 이동
        shutil.move(str(source_path), str(target_path))
        print(f"성공: 파일이 이동되었습니다.")
        print(f"  소스: {source_path}")
        print(f"  대상: {target_path}")
        return True
        
    except Exception as e:
        print(f"오류 발생: {e}")
        return False

if __name__ == "__main__":
    import sys
    
    # 명령줄 인자 확인
    if len(sys.argv) > 1 and sys.argv[1] == "watch":
        # 파일 감시 모드
        from file_watcher import watch_yolo_folder
        print("파일 감시 모드로 시작합니다...")
        watch_yolo_folder(scan_existing=True)
    else:
        # 기존 기능 (파일 이동)
        move_image_to_yolo_folder()

