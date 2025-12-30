import cv2
import os

class FaceDetect:
    def __init__(self):
        # app/data/opendv 폴더의 경로 설정
        base_dir = os.path.dirname(__file__)
        data_dir = os.path.join(base_dir, '..', 'data', 'opendv')
        self._cascade = os.path.join(data_dir, 'haarcascade_frontalface_alt.xml')
        # 처리할 이미지 리스트
        self._images = [
            os.path.join(data_dir, 'channels4_profile.jpg'),
            os.path.join(data_dir, 'lena.jpg')
        ]

    def detect_faces(self, img_path):
        """
        이미지에서 얼굴을 감지하고 표시합니다.
        """
        cascade = cv2.CascadeClassifier(self._cascade)
        img = cv2.imread(img_path)
        
        if img is None:
            print(f"이미지를 로드할 수 없습니다: {img_path}")
            return None
        
        face = cascade.detectMultiScale(img, minSize=(30, 30))
        
        if len(face) == 0:
            print(f"얼굴을 찾을 수 없습니다: {os.path.basename(img_path)}")
            return None
        
        print(f"\n=== {os.path.basename(img_path)} ===")
        for idx, (x, y, w, h) in enumerate(face):
            print(f"얼굴인식 인덱스: {idx}")
            print(f"얼굴인식 좌표: x={x}, y={y}, w={w}, h={h}")
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
        
        return img

    def read_file(self):
        """
        모든 이미지에서 얼굴을 감지하고 표시합니다.
        """
        for img_path in self._images:
            result_img = self.detect_faces(img_path)
            
            if result_img is not None:
                # 결과 이미지 저장
                base_name = os.path.splitext(os.path.basename(img_path))[0]
                output_path = f"{base_name}-face.png"
                cv2.imwrite(output_path, result_img)
                print(f"결과 이미지 저장: {output_path}")
                
                # 결과 이미지 표시
                cv2.imshow(f"Face Detection - {os.path.basename(img_path)}", result_img)
                cv2.waitKey(0)
                cv2.destroyAllWindows()

if __name__ == "__main__":
    face_detect = FaceDetect()
    face_detect.read_file()