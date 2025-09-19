# 🔧 Adding Erlang to Windows PATH

Your Erlang installation has been found at: `C:\Program Files\Erlang OTP\bin`

## 🎯 **Method 1: Using System Properties (Recommended)**

### **Step 1: Open System Properties**

1. **Press `Win + R`** to open Run dialog
2. **Type**: `sysdm.cpl` and press Enter
3. **Click** "Advanced" tab
4. **Click** "Environment Variables..." button

### **Step 2: Edit PATH Variable**

1. In **"System variables"** section (bottom), find and select **"Path"**
2. **Click** "Edit..." button
3. **Click** "New" button
4. **Add this path**: `C:\Program Files\Erlang OTP\bin`
5. **Click** "OK" on all dialogs

### **Step 3: Verify Installation**

1. **Close all** PowerShell/Command Prompt windows
2. **Open new** PowerShell as Administrator
3. **Test**: `erl -version`

## 🚀 **Method 2: Using PowerShell (Administrator Required)**

### **Run as Administrator:**

```powershell
# Add to System PATH permanently
$CurrentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$NewPath = $CurrentPath + ";C:\Program Files\Erlang OTP\bin"
[Environment]::SetEnvironmentVariable("Path", $NewPath, "Machine")

# Refresh current session
$env:PATH = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
```

## 🔧 **Method 3: Using Command Prompt (Administrator Required)**

### **Run as Administrator:**

```cmd
setx /M PATH "%PATH%;C:\Program Files\Erlang OTP\bin"
```

## ✅ **Verification Steps**

### **Test Erlang Installation:**

```powershell
# Check if Erlang is in PATH
where erl

# Test Erlang version
erl -version

# Test Erlang shell (type 'q().' to exit)
erl
```

### **Expected Output:**

``` cmd
PS> where erl
C:\Program Files\Erlang OTP\bin\erl.exe

PS> erl -version
Erlang (SMP,ASYNC_THREADS) (BEAM) emulator version 16.1
```

## 🐰 **Next: Install RabbitMQ**

Once Erlang is in PATH, you can install RabbitMQ:

### **Using Chocolatey (Administrator PowerShell):**

```powershell
choco install rabbitmq -y
rabbitmq-plugins enable rabbitmq_management
net start RabbitMQ
```

### **Manual Installation:**

1. **Download RabbitMQ**: <https://www.rabbitmq.com/install-windows.html>
2. **Run installer** as Administrator
3. **Enable management plugin**:

   ```cmd
   cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-*\sbin"
   rabbitmq-plugins enable rabbitmq_management
   ```

## 🚨 **Troubleshooting**

### **If PATH doesn't work:**

1. **Restart your computer** (PATH changes require restart)
2. **Check spelling** of the path
3. **Verify Erlang location**: `C:\Program Files\Erlang OTP\bin\erl.exe`

### **If Chocolatey still fails:**

1. **Run PowerShell as Administrator**
2. **Verify Erlang in PATH**: `where erl`
3. **Clear Chocolatey cache**: `choco cache clear`
4. **Try manual RabbitMQ installation**

## 📝 **Quick Test Commands**

After adding to PATH, test with these commands:

```powershell
# Test Erlang
erl -version

# Test PATH
where erl

# Install RabbitMQ
choco install rabbitmq -y

# Enable RabbitMQ management
rabbitmq-plugins enable rabbitmq_management

# Start RabbitMQ
    net start RabbitMQ

# Test RabbitMQ
rabbitmqctl status
```

## 🎯 **Success Indicators**

✅ **`erl -version`** shows Erlang version
✅ **`where erl`** shows path to erl.exe
✅ **RabbitMQ installs** without "Erlang not found" error
✅ **RabbitMQ management** accessible at <http://localhost:15672>

Once Erlang is in PATH, your RabbitMQ installation should work perfectly!
