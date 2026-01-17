#!/bin/bash
# Medical STT System - Automated Setup Script
# Supports: Ubuntu, Debian, Raspberry Pi OS

set -e

echo "=========================================="
echo "🏥 Medical STT System - Setup"
echo "=========================================="
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo -e "${RED}❌ Do not run as root. Run as normal user.${NC}"
   exit 1
fi

# Detect OS
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$NAME
    echo -e "${GREEN}✓${NC} Detected OS: $OS"
else
    echo -e "${RED}❌ Cannot detect OS${NC}"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓${NC} Python version: $PYTHON_VERSION"

# Check available disk space
AVAILABLE_SPACE=$(df -h . | awk 'NR==2 {print $4}')
echo -e "${GREEN}✓${NC} Available disk space: $AVAILABLE_SPACE"

echo ""
echo "=========================================="
echo "📦 Installing System Dependencies"
echo "=========================================="

# Update package list
echo -e "${YELLOW}⏳${NC} Updating package list..."
sudo apt-get update -qq

# Install required packages
echo -e "${YELLOW}⏳${NC} Installing portaudio, build tools..."
sudo apt-get install -y \
    portaudio19-dev \
    python3-pip \
    python3-dev \
    gcc \
    wget \
    unzip \
    alsa-utils > /dev/null 2>&1

echo -e "${GREEN}✅${NC} System dependencies installed"

echo ""
echo "=========================================="
echo "🐍 Installing Python Dependencies"
echo "=========================================="

# Create virtual environment (recommended)
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⏳${NC} Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo -e "${YELLOW}⏳${NC} Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1

# Install Python packages
echo -e "${YELLOW}⏳${NC} Installing vosk, pyaudio, psutil..."
pip install vosk==0.3.45 > /dev/null 2>&1
pip install pyaudio==0.2.14 > /dev/null 2>&1
pip install psutil==5.9.8 > /dev/null 2>&1

echo -e "${GREEN}✅${NC} Python dependencies installed"

echo ""
echo "=========================================="
echo "📥 Downloading Vosk Model"
echo "=========================================="

MODEL_NAME="vosk-model-small-en-us-0.15"
MODEL_URL="https://alphacephei.com/vosk/models/${MODEL_NAME}.zip"

if [ -d "$MODEL_NAME" ]; then
    echo -e "${GREEN}✓${NC} Model already exists: $MODEL_NAME"
else
    echo -e "${YELLOW}⏳${NC} Downloading $MODEL_NAME (39 MB)..."
    wget -q --show-progress "$MODEL_URL"
    
    echo -e "${YELLOW}⏳${NC} Extracting model..."
    unzip -q "${MODEL_NAME}.zip"
    rm "${MODEL_NAME}.zip"
    
    echo -e "${GREEN}✅${NC} Model downloaded and extracted"
fi

# Verify model size
MODEL_SIZE=$(du -sh "$MODEL_NAME" | cut -f1)
echo -e "${GREEN}✓${NC} Model size: $MODEL_SIZE"

echo ""
echo "=========================================="
echo "🎤 Testing Audio Device"
echo "=========================================="

# List audio devices
echo -e "${YELLOW}ℹ️${NC}  Available audio devices:"
arecord -l 2>/dev/null || echo "  (Run 'arecord -l' to see devices)"

# Test microphone access
if arecord -d 1 -f cd test.wav > /dev/null 2>&1; then
    rm -f test.wav
    echo -e "${GREEN}✅${NC} Microphone access OK"
else
    echo -e "${YELLOW}⚠️${NC}  Microphone test failed (may work with USB mic)"
fi

echo ""
echo "=========================================="
echo "📋 Running Tests"
echo "=========================================="

# Run test suite if available
if [ -f "test_medical_stt.py" ]; then
    echo -e "${YELLOW}⏳${NC} Running medical vocabulary tests..."
    python test_medical_stt.py
else
    echo -e "${YELLOW}ℹ️${NC}  Test file not found (optional)"
fi

echo ""
echo "=========================================="
echo "✅ Setup Complete!"
echo "=========================================="
echo ""
echo "📝 Quick Start:"
echo ""
echo "  1. Activate virtual environment:"
echo "     ${GREEN}source venv/bin/activate${NC}"
echo ""
echo "  2. Run the application:"
echo "     ${GREEN}python stt_prescription.py${NC}"
echo ""
echo "  3. Or run tests:"
echo "     ${GREEN}python test_medical_stt.py${NC}"
echo ""
echo "=========================================="
echo "📊 System Information"
echo "=========================================="
echo "Model:        $MODEL_NAME"
echo "Model Size:   $MODEL_SIZE"
echo "Python:       $PYTHON_VERSION"
echo "OS:           $OS"
echo "Disk Free:    $AVAILABLE_SPACE"
echo "=========================================="
echo ""
echo -e "${GREEN}🎉 Ready for offline medical transcription!${NC}"
echo ""

# Create a simple launcher script
cat > run.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
python stt_prescription.py
EOF

chmod +x run.sh

echo -e "${GREEN}✓${NC} Created launcher script: ${GREEN}./run.sh${NC}"
echo ""