""" verification code
import torch
print(torch.__version__)
"""


import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import transforms
from torchvision.datasets import ImageFolder
from torch.utils.data import DataLoader,random_split,Subset
import os

# Ensure SSL certs are available for dataset downloads (fixes CERTIFICATE_VERIFY_FAILED on macOS)
try:
    import certifi

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

# Optionally inject system trust store if available
try:
    import truststore

    truststore.inject_into_ssl()
except Exception:
    pass

#In PyTorch, you don’t explicitly create an “input layer” like you might in old-school neural networks.
#The input is implicitly defined by your data.

#All PyTorch Models inherit from nn.Module
class SimpleCNN(nn.Module):
    
    def __init__(self):
        
        super(SimpleCNN, self).__init__()
     
        # 2 convolutional layers lets the model learn more complex features
        # 1st paramater is input channels,2nd paramater refers to feature maps created, 3rd window scanner size
        self.conv1 = nn.Conv2d(3, 16, kernel_size=3, padding=1)
        
        #pooling reduces dimensionality
        self.pool = nn.MaxPool2d(2,2) 

        #hidden layer
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3, padding=1)

        # One fully connected layer... 
        # the internal multiplication is determined by... 

        #hidden layer
        self.fc1 = nn.Linear(32 * 12* 12, 128)
        # Output layer creation 
        self.fc2 = nn.Linear(128,26)  # 26 because of 26 tools

    
    #forward processing step... x is our input image batch
    def forward(self, x):
       
        x = torch.relu(self.conv1(x))
        x = self.pool(x)
       # print(x.shape)
        x = torch.relu(self.conv2(x))
        x = self.pool(x)
       # print(x.shape)
        x = x.view(x.size(0), -1)

        x = torch.relu(self.fc1(x))

        x = self.fc2(x)
        return x    


# Load MNIST data
#transform = transforms.ToTensor()
#train_data = datasets.MNIST('./data', train=True, download=True, transform=transform)
#train_loader = DataLoader(train_data, batch_size=32, shuffle=True)

#important custom training data
transform = transforms.Compose([
        transforms.Resize((48,48)), #resize images to uniform size... small is also reduces computation time
        transforms.ToTensor()       #convert to PyTorch Tensors. Convert 0-255 pixel values to 0-1 floats
])

#ImageFolder function automaticall labesl images by subfolder name... thus no manual labeling
trainData = ImageFolder (root = r'C:\Users\cgar0\Desktop\Subset', transform=transform)

train_size = int(0.8*len(trainData))
val_size = len(trainData) - train_size
train_subset, val_subset = random_split(trainData,[train_size,val_size])
#Subset = Subset(trainData, range(0,1000))
trainLoader = DataLoader(train_subset, batch_size=32, shuffle=True)
valLoader = DataLoader(val_subset, batch_size=32, shuffle=True)

# Create model, loss, optimizer
model = SimpleCNN()
criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

# Reaching an epoch means that the AI has seen every unique training image at least once. 
# However too many epochs could overfit data

# Max error setting to have convergence based stop condition

maxError = .05

epochs = 10

for epoch in range(epochs):

    print("Training...")
    #set model to training mode
    model.train()

    error = 0

    for batch_idx, (data, target) in enumerate(trainLoader):
       
        # Forward pass
        output = model(data)
        loss = criterion(output, target)

        # Backward pass
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    # VALIDATION PHASE - Test the model
    print("Validating...")
    model.eval()  # Set to evaluation mode
    
    val_loss = 0
    correct = 0
    total = 0
    
    with torch.no_grad():  # Don't calculate gradients during validation
        for data, target in valLoader:
            output = model(data)
            loss = criterion(output, target)
            val_loss += loss.item()
            
            # Calculate accuracy
            _, predicted = torch.max(output.data, 1)
            total += target.size(0)
            correct += (predicted == target).sum().item()
    
    avg_val_loss = val_loss / len(valLoader)
    accuracy = 100 * correct / total
    
    print(f"Epoch {epoch+1} - Validation Loss: {avg_val_loss:.4f}, Accuracy: {accuracy:.2f}%")
    
    # Check stop condition based on validation loss
    if avg_val_loss < maxError:
        print(f"Target error reached! Validation loss {avg_val_loss:.4f} < {maxError}")
        torch.save(model.state_dict(), "tool_cnn_weights.pth")
        print("Model weights saved!")
        break
       
print("Done!")
torch.save(model.state_dict(), "tool_cnn_weights.pth")
print("Model weights saved!")
