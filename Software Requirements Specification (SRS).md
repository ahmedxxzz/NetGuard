# 1. Project Overview

**1.1 Product Name**
NetGuard: ZXHN H168N Controller & Quota Manager

**1.2 Purpose**
The application serves as a centralized dashboard for home network administrators. It combines low-level hardware control of the ZTE ZXHN H168N router with high-level ISP quota tracking (via the `my.te.eg` API). Its primary goal is to prevent internet service interruptions caused by premature quota exhaustion through automated usage monitoring and hardware intervention.

**1.3 Scope**
The software acts as a wrapper around two backend modules:
1.  **Router Controller:** Manages Wi-Fi state, LAN ports, and MAC filtering.
2.  **Quota Checker:** Retrieves real-time consumption data from the ISP.

**1.4 User Interface Strategy**
The application will utilize **CustomTkinter** to provide a modern, dark-mode-compliant, and touch-friendly interface suitable for Windows environments.

---

# 2. Functional Requirements (Manual Mode)

This section details the GUI elements required for direct user interaction. The interface shall be divided into tabbed views to separate logic.

### 2.1 Authentication Dashboard
*   **Input Fields:**
    *   **Router Credentials:** IP Address (Default: 192.168.1.1), Username, Password.
    *   **ISP Credentials:** Landline Number, Account Password.
*   **Action:** "Connect & Save" button.
    *   Validates router login via `ControllRouter.Login()`.
    *   Validates ISP login via `QuotaChecker.Login()`.
    *   Visual Status Indicators (Green/Red LEDs) for both connections.

### 2.2 Quota Monitoring Tab
*   **Data Display:**
    *   **Progress Bar:** Visual representation of `used_quota` vs. `total_quota`.
    *   **Text Labels:** "Remaining GB," "Used GB," "Days Remaining in Cycle."
*   **Refresh Mechanism:** A "Sync Now" button to force a call to `QuotaChecker.get_quota_detailes()`.

### 2.3 Router Control Tab
*   **Wi-Fi Management:**
    *   **Toggle Switch:** Sends `open_close_wifi(1)` or `(0)` based on state.
*   **LAN Port Management:**
    *   **Visual Grid:** Four switches representing LAN Ports 1-4.
    *   **Logic:** Toggling a switch updates the `ports_to_close` list and calls `Connect_Disconnect_LAN_PORTS`.
*   **Device Whitelist Manager:**
    *   **List View:** Displays currently whitelisted MACs using `get_whitelisted_Macs()`.
    *   **Add Device:** Inputs for Name and MAC -> Calls `add_Mac_to_the_whitelist()`.
    *   **Remove Device:** Button next to list items -> Calls `delete_Mac_from_the_whitelist()`.

### 2.4 Connected Devices Tab
*   **Scan Button:** Triggers `get_connected_Macs()`.
*   **Data Table:** Displays Hostname, MAC, and IP.
*   **Quick Action:** A "Block" button next to each device which automatically captures the MAC and removes it from the Whitelist (if Whitelist logic is active).

---

# 3. Functional Requirements (Automatic Mode)

This section defines the "Smart" logic that runs in the background to enforce quota limits.

### 3.1 Quota Logic Configuration
To function, the user must configure the "Budgeting Rules" in the settings:
*   **Total Monthly Quota:** (e.g., 140 GB, 200 GB).
*   **Billing Cycle Start Day:** (e.g., Day 1, Day 5 of the month).
*   **Safety Margin:** A percentage buffer (e.g., 5%) before triggering actions.

### 3.2 The Calculation Engine
The application must calculate the **Daily Expected Limit** using the following logic:
1.  Calculate `Days_In_Cycle` (usually 30).
2.  Calculate `Daily_Budget` = `Total_Quota` / `Days_In_Cycle`.
3.  Calculate `Current_Day_Index` = (Current Date - Billing Start Date).
4.  **Threshold Limit** = `Daily_Budget` * `Current_Day_Index`.

*If `QuotaChecker.used_quota` > `Threshold Limit`, the system flags an **Over-Budget Event**.*

### 3.3 Automated Action Triggers (The Enforcement System)
Upon detecting an Over-Budget Event, the system must execute one of three user-selected actions. The GUI must allow the user to select one of these "Penalty Modes" via a Radio Button group.

#### **Option A: The "Nuclear" Option (Wi-Fi Blackout)**
*   **Description:** Completely disables wireless access to stop all mobile consumption immediately.
*   **Implementation:** Calls `ControllRouter.open_close_wifi(0)`.
*   **Recovery:** User must manually re-enable Wi-Fi or wait until the next day when the budget recalculates.

#### **Option B: The "Ethernet Lockdown" (LAN Port Restriction)**
*   **Description:** Disables specific physical ports (e.g., Port 4 connected to a gaming console or Smart TV) while leaving Wi-Fi open for phones.
*   **Implementation:**
    *   User pre-selects "Penalty Ports" in settings (e.g., [1, 1, 1, 0]).
    *   System calls `Connect_Disconnect_LAN_PORTS([1, 1, 1, 0])`.

#### **Option C: The "Penalty Box" (Whitelist Ejection)**
*   **Description:** Removes a specific, high-bandwidth device (e.g., "Kids_PC") from the allowed Whitelist, kicking them off the network.
*   **Implementation:**
    *   User pre-defines a target MAC address for penalty.
    *   System calls `delete_Mac_from_the_whitelist(Mac=Target_MAC)`.

### 3.4 Polling Frequency
*   The application shall execute the check loop every **X minutes** (User configurable, default: 60 minutes).
*   The loop must check for `ControllRouter` connectivity before attempting actions to prevent crashing if the router is rebooting.

---

# 4. Non-Functional Requirements

### 4.1 Performance & Concurrency
*   **Threading:** All network requests (API calls to TE or the Router) **must** run in a separate background thread (`threading.Thread`). The CustomTkinter GUI main loop must never be blocked by `requests.get` or `time.sleep`.
*   **Retry Logic:** The system must tolerate intermittent timeouts from the router (common with the H168N model) without crashing.

### 4.2 Security
*   **Credential Storage:** Passwords (Router and ISP) must **not** be stored in plain text.
    *   *Requirement:* Use `cryptography.fernet` or the OS `keyring` library to store credentials in a local `config.enc` file.
*   **SSL Verification:** Due to the self-signed certificate on the router, the application handles SSL warnings. The UI should not popup console warnings regarding `InsecureRequestWarning`.

### 4.3 Reliability
*   **Session Management:** The Router Controller uses session tokens. The automation loop must allow for "Re-Login" if the token expires (Status Code 403/302) during a background check.

### 4.4 Usability
*   **System Tray:** The application should support "Minimize to Tray" to keep the automation loop running without cluttering the taskbar.
*   **Notifications:** (Optional) Windows Toast Notifications when an automated action is triggered (e.g., "Daily Limit Exceeded: Wi-Fi disabled").

---

# 5. Technical Architecture & Dependencies

### 5.1 Technology Stack
*   **Language:** Python 3.10+
*   **GUI Framework:** CustomTkinter (CTK)
*   **HTTP Client:** `requests` (with `urllib3` for SSL suppression)
*   **Data Parsing:** `xml.etree.ElementTree` (for Router XML), `json` (for ISP API).

### 5.2 File Structure
```text
/NetGuard
│
├── /assets                 # Icons and images
├── /core
│   ├── router_api.py       # (Refactored ZXHN_H168N_Router_Controler.py)
│   ├── quota_api.py        # (Refactored quota_checker.py)
│   └── security.py         # Encryption/Decryption helpers
│
├── /ui
│   ├── main_window.py      # Main CTK setup
│   └── tabs.py             # Tab classes
│
├── config.enc              # Encrypted credentials
├── main.py                 # Entry point & Thread management
└── requirements.txt
```

### 5.3 Required Python Packages
```text
customtkinter
requests
urllib3
cryptography
Pillow (for UI images)
plyer (for system notifications)
```