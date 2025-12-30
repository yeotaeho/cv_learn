# 머신러닝 학습의 Hello World 와 같은 MNIST(손글씨 숫자 인식) 문제를 신경망으로 풀어봅니다.
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import os


class MNISTNet(nn.Module):
    """
    MNIST 손글씨 숫자 인식을 위한 신경망 모델
    784(입력) -> 256 -> 256 -> 10(출력)
    """
    def __init__(self):
        super(MNISTNet, self).__init__()
        # 첫 번째 히든 레이어: 784 -> 256
        self.fc1 = nn.Linear(784, 256)
        # 두 번째 히든 레이어: 256 -> 256
        self.fc2 = nn.Linear(256, 256)
        # 출력 레이어: 256 -> 10
        self.fc3 = nn.Linear(256, 10)
        # ReLU 활성화 함수
        self.relu = nn.ReLU()
    
    def forward(self, x):
        # 입력 데이터를 평탄화 (배치 크기, 784)
        x = x.view(-1, 784)
        # 첫 번째 레이어 통과
        x = self.relu(self.fc1(x))
        # 두 번째 레이어 통과
        x = self.relu(self.fc2(x))
        # 출력 레이어 통과 (softmax는 손실 함수에서 처리)
        x = self.fc3(x)
        return x


def train_model(model, train_loader, device, epochs=15):
    """
    모델을 학습시킵니다.
    """
    # 손실 함수: Cross Entropy Loss (softmax 포함)
    criterion = nn.CrossEntropyLoss()
    # 옵티마이저: Adam (학습률 0.001)
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    
    model.train()
    
    for epoch in range(epochs):
        total_cost = 0
        batch_count = 0
        
        for batch_idx, (data, target) in enumerate(train_loader):
            # 데이터를 디바이스로 이동
            data, target = data.to(device), target.to(device)
            
            # 옵티마이저 초기화
            optimizer.zero_grad()
            
            # 순전파
            output = model(data)
            loss = criterion(output, target)
            
            # 역전파
            loss.backward()
            optimizer.step()
            
            total_cost += loss.item()
            batch_count += 1
        
        avg_cost = total_cost / batch_count
        print(f'Epoch: {epoch + 1:04d}, Avg. cost = {avg_cost:.3f}')
    
    print('최적화 완료!')


def evaluate_model(model, test_loader, device):
    """
    모델의 정확도를 평가합니다.
    """
    model.eval()
    correct = 0
    total = 0
    
    with torch.no_grad():
        for data, target in test_loader:
            data, target = data.to(device), target.to(device)
            output = model(data)
            # 가장 높은 확률을 가진 클래스를 예측값으로 선택
            _, predicted = torch.max(output.data, 1)
            total += target.size(0)
            correct += (predicted == target).sum().item()
    
    accuracy = 100 * correct / total
    print(f'정확도: {accuracy:.2f}%')
    return accuracy


if __name__ == '__main__':
    # 디바이스 설정 (GPU 사용 가능하면 GPU, 아니면 CPU)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'사용 디바이스: {device}')
    
    # 데이터 전처리: 이미지를 텐서로 변환하고 정규화
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((0.1307,), (0.3081,))  # MNIST 데이터셋의 평균과 표준편차
    ])
    
    # 데이터 경로 설정
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'number-mnist')
    
    # MNIST 데이터셋 로드
    # 데이터가 없으면 자동으로 다운로드합니다
    train_dataset = datasets.MNIST(
        root=data_dir,
        train=True,
        download=True,
        transform=transform
    )
    
    test_dataset = datasets.MNIST(
        root=data_dir,
        train=False,
        download=True,
        transform=transform
    )
    
    # 데이터 로더 생성
    batch_size = 100
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True
    )
    
    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False
    )
    
    # 모델 생성 및 디바이스로 이동
    model = MNISTNet().to(device)
    
    # 모델 학습
    print('신경망 모델 학습 시작...')
    train_model(model, train_loader, device, epochs=15)
    
    # 모델 평가
    print('\n결과 확인...')
    evaluate_model(model, test_loader, device)

