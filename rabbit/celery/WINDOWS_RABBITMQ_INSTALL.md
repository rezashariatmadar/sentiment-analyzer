# 🐰 RabbitMQ Installation Guide for Windows

## Step 1: Install Erlang/OTP (Required)

1. **Download Erlang**:
   - Go to: <https://www.erlang.org/downloads>
   - Download the Windows installer (e.g., `otp_win64_26.2.exe`)

2. **Install Erlang**:
   - Run the installer as Administrator
   - Accept the license and install to default location
   - Add to PATH when prompted

3. **Verify Erlang**:

   ```cmd
   erl -version
   ```

## Step 2: Install RabbitMQ

1. **Download RabbitMQ**:
   - Go to: <https://www.rabbitmq.com/install-windows.html>
   - Download the Windows installer (e.g., `rabbitmq-server-3.12.10.exe`)

2. **Install RabbitMQ**:
   - Run the installer as Administrator
   - Install to default location (C:\Program Files\RabbitMQ Server)
   - The service will start automatically

3. **Enable Management Plugin**:

   ```cmd
   # Open Command Prompt as Administrator
   cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-3.12.10\sbin"
   rabbitmq-plugins enable rabbitmq_management
   ```

4. **Start RabbitMQ Service**:

   ```cmd
   # Start the service
   net start RabbitMQ
   
   # Or use RabbitMQ commands
   rabbitmq-server start
   ```

## Step 3: Verify Installation

1. **Check Service Status**:
   - Open Services (services.msc)
   - Look for "RabbitMQ" service - should be "Running"

2. **Access Management Interface**:
   - Open browser: <http://localhost:15672>
   - Login: username=`guest`, password=`guest`

3. **Test Connection**:

   ```cmd
   rabbitmqctl status
   ```

## Step 4: Alternative - Using Chocolatey (Easier)

If you have Chocolatey installed:

```powershell
# Install both Erlang and RabbitMQ
choco install rabbitmq

# Enable management plugin
rabbitmq-plugins enable rabbitmq_management
```

## Step 5: Alternative - Using Docker (Recommended for Development)

```powershell
# Pull and run RabbitMQ with management
docker run -d --name rabbitmq ^
  -p 5672:5672 ^
  -p 15672:15672 ^
  -e RABBITMQ_DEFAULT_USER=admin ^
  -e RABBITMQ_DEFAULT_PASS=admin123 ^
  rabbitmq:3.12-management

# Access at: http://localhost:15672 (admin/admin123)
```

## 🚨 Troubleshooting

### Common Issues

1. **"Erlang not found"**:
   - Ensure Erlang is installed first
   - Check PATH environment variable

2. **Service won't start**:
   - Run Command Prompt as Administrator
   - Check Windows Event Logs for errors

3. **Port conflicts**:
   - Default ports: 5672 (AMQP), 15672 (Management)
   - Check if ports are already in use: `netstat -an | findstr :5672`

4. **Permission issues**:
   - Run all commands as Administrator
   - Check Windows Defender/Antivirus

### Quick Fix Commands

```cmd
# Restart RabbitMQ service
net stop RabbitMQ
net start RabbitMQ

# Reset RabbitMQ (if needed)
rabbitmqctl stop_app
rabbitmqctl reset
rabbitmqctl start_app

# Check logs
rabbitmqctl log_tail
```

## ✅ Success Indicators

- ✅ RabbitMQ service running in Services
- ✅ Management UI accessible at <http://localhost:15672>
- ✅ `rabbitmqctl status` shows running node
- ✅ Can login to management interface

Once RabbitMQ is running, return to the main setup process!
