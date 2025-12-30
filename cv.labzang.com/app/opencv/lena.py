import cv2

class Lena:
    def __init__(self):
        self.fname = '../data/opendv/lena.jpg'

    def execute(self):
        original = cv2.imread(self.fname, cv2.IMREAD_COLOR)
        gray = cv2.imread(self.fname, cv2.COLOR_BGR2GRAY)
        unchanged = cv2.imread(self.fname, cv2.COLOR_GRAY2BGR)

        """
        이미지 읽기에는 위 3가지 속성이 존재함.
        대신에 1, 0, -1 을 사용해도 됨.
        """
        cv2.imwrite('original.png', original)
        cv2.imwrite('gray.png', gray)
        cv2.imwrite('unchanged.png', unchanged)
        cv2.imshow('Original', original)
        cv2.imshow('Gray', gray)
        cv2.imshow('Unchanged', unchanged)
        cv2.waitKey(0)
        cv2.destroyAllWindows() # 윈도우종료

if __name__ == "__main__":
    lena = Lena()
    lena.execute()