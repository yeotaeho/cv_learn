import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import matplotlib.pyplot as plt
import numpy as np
import os


class MnistTest:
    def __init__(self):
        self.class_names = ['T-shirt/top', 'Trouser', 'Pullover', 'Dress', 'Coat',
                           'Sandal', 'Shirt', 'Sneaker', 'Bag', 'Ankle boot']
    
    def create_model(self):
        """
        Fashion-MNIST 모델을 생성하고 학습시킵니다.
        """
        # 디바이스 설정 (GPU 사용 가능하면 GPU, 아니면 CPU)
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f'사용 디바이스: {device}')
        
        # 데이터 전처리: 이미지를 텐서로 변환하고 정규화 (0~1 범위)
        transform = transforms.Compose([
            transforms.ToTensor()
        ])
        
        # 데이터 경로 설정
        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'fashion-mnist')
        
        # Fashion-MNIST 데이터셋 로드
        # 데이터가 없으면 자동으로 다운로드합니다
        train_dataset = datasets.FashionMNIST(
            root=data_dir,
            train=True,
            download=True,
            transform=transform
        )
        
        test_dataset = datasets.FashionMNIST(
            root=data_dir,
            train=False,
            download=True,
            transform=transform
        )
        
        # 데이터 로더 생성
        train_loader = DataLoader(
            train_dataset,
            batch_size=32,
            shuffle=True
        )
        
        test_loader = DataLoader(
            test_dataset,
            batch_size=32,
            shuffle=False
        )
        
        # 데이터를 numpy 배열로 변환 (시각화용)
        # 전체 데이터셋을 메모리로 로드
        train_images = []
        train_labels = []
        for images, labels in train_loader:
            train_images.append(images.numpy())
            train_labels.append(labels.numpy())
        train_images = np.concatenate(train_images, axis=0)
        train_labels = np.concatenate(train_labels, axis=0)
        
        # 이미지 데이터를 (N, 28, 28) 형태로 변환하고 0~1 범위로 정규화
        train_images = train_images.squeeze(1)  # (N, 1, 28, 28) -> (N, 28, 28)
        
        # 시각화: 처음 25개 이미지 표시
        plt.figure(figsize=(10, 10))
        for i in range(25):
            plt.subplot(5, 5, i + 1)
            plt.xticks([])
            plt.yticks([])
            plt.grid(False)
            plt.imshow(train_images[i], cmap=plt.cm.binary)
            plt.xlabel(self.class_names[train_labels[i]])
        # plt.show()  # 주석 처리 (필요시 활성화)
        
        # 모델 정의
        """
        relu (Rectified Linear Unit 정류한 선형 유닛)
        미분 가능한 0과 1사이의 값을 갖도록 하는 알고리즘
        softmax
        nn (neural network)의 최상위층에서 사용되며 classification을 위한 function
        결과를 확률값으로 해석하기 위한 알고리즘
        """
        model = FashionNet().to(device)
        
        # 손실 함수와 옵티마이저 설정
        criterion = nn.CrossEntropyLoss()  # sparse_categorical_crossentropy와 동일
        optimizer = optim.Adam(model.parameters())
        
        # 학습
        print('\n학습 시작...')
        model.train()
        for epoch in range(5):
            running_loss = 0.0
            for batch_idx, (images, labels) in enumerate(train_loader):
                images, labels = images.to(device), labels.to(device)
                
                # 순전파
                optimizer.zero_grad()
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                # 역전파
                loss.backward()
                optimizer.step()
                
                running_loss += loss.item()
            
            print(f'Epoch {epoch + 1}/5, Loss: {running_loss / len(train_loader):.4f}')
        
        # 테스트
        print('\n테스트 시작...')
        model.eval()
        correct = 0
        total = 0
        test_images_list = []
        test_labels_list = []
        
        with torch.no_grad():
            for images, labels in test_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()
                
                # 시각화를 위해 데이터 저장
                test_images_list.append(images.cpu().numpy())
                test_labels_list.append(labels.cpu().numpy())
        
        test_acc = correct / total
        print(f'\n테스트 정확도: {test_acc:.4f}')
        
        # 예측
        print('\n예측 시작...')
        predictions_list = []
        test_images_np = []
        test_labels_np = []
        
        model.eval()
        with torch.no_grad():
            for images, labels in test_loader:
                images = images.to(device)
                outputs = model(images)
                # softmax 적용하여 확률값으로 변환
                probs = torch.nn.functional.softmax(outputs, dim=1)
                predictions_list.append(probs.cpu().numpy())
                test_images_np.append(images.cpu().numpy())
                test_labels_np.append(labels.numpy())
        
        predictions = np.concatenate(predictions_list, axis=0)
        test_images = np.concatenate(test_images_np, axis=0)
        test_labels = np.concatenate(test_labels_np, axis=0)
        
        # 이미지 데이터를 (N, 28, 28) 형태로 변환
        test_images = test_images.squeeze(1)  # (N, 1, 28, 28) -> (N, 28, 28)
        
        print(f'예측 결과 샘플 (인덱스 3): {predictions[3]}')
        
        # 10개 클래스에 대한 예측을 그래프화
        arr = [predictions, test_labels, test_images]
        return arr
    
    def plot_image(self, i, predictions_array, true_label, img):
        """
        이미지와 예측 결과를 시각화합니다.
        """
        print(' === plot_image 로 진입 ===')
        predictions_array, true_label, img = predictions_array[i], true_label[i], img[i]
        plt.grid(False)
        plt.xticks([])
        plt.yticks([])
        
        plt.imshow(img, cmap=plt.cm.binary)
        # plt.show()  # 주석 처리 (필요시 활성화)
        
        predicted_label = np.argmax(predictions_array)
        if predicted_label == true_label:
            color = 'blue'
        else:
            color = 'red'
        
        plt.xlabel("{} {:2.0f}% ({})".format(self.class_names[predicted_label],
                                              100 * np.max(predictions_array),
                                              self.class_names[true_label]),
                   color=color)
    
    @staticmethod
    def plot_value_array(i, predictions_array, true_label):
        """
        예측 확률값을 막대 그래프로 시각화합니다.
        """
        predictions_array, true_label = predictions_array[i], true_label[i]
        plt.grid(False)
        plt.xticks([])
        plt.yticks([])
        thisplot = plt.bar(range(10), predictions_array, color="#777777")
        plt.ylim([0, 1])
        predicted_label = np.argmax(predictions_array)
        
        thisplot[predicted_label].set_color('red')
        thisplot[true_label].set_color('blue')


class FashionNet(nn.Module):
    """
    Fashion-MNIST 분류를 위한 신경망 모델
    28x28 입력 -> Flatten -> 128 -> 10(출력)
    """
    def __init__(self):
        super(FashionNet, self).__init__()
        # Flatten: 28x28 -> 784
        # Dense 레이어: 784 -> 128 (ReLU 활성화)
        self.fc1 = nn.Linear(28 * 28, 128)
        self.relu = nn.ReLU()
        # 출력 레이어: 128 -> 10 (softmax는 추론 시 적용)
        self.fc2 = nn.Linear(128, 10)
    
    def forward(self, x):
        # 입력 데이터를 평탄화 (배치 크기, 784)
        x = x.view(-1, 28 * 28)
        # 첫 번째 레이어 통과 (ReLU)
        x = self.relu(self.fc1(x))
        # 출력 레이어 통과 (softmax는 손실 함수나 추론 시 적용)
        x = self.fc2(x)
        return x


if __name__ == '__main__':
    # MnistTest 인스턴스 생성
    mnist_test = MnistTest()
    
    # 모델 생성 및 학습
    result = mnist_test.create_model()
    predictions, test_labels, test_images = result
    
    # 예시: 첫 번째 이미지 시각화
    print('\n이미지 시각화 예시 (인덱스 0)...')
    mnist_test.plot_image(0, predictions, test_labels, test_images)
    
    # 예시: 예측 확률값 시각화
    print('\n예측 확률값 시각화 예시 (인덱스 0)...')
    mnist_test.plot_value_array(0, predictions, test_labels)
    
    print('\n완료!')

