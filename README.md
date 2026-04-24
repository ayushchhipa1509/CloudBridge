<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Oracle_Cloud-F80000?style=for-the-badge&logo=oracle&logoColor=white" />
  <img src="https://img.shields.io/badge/Microsoft_Azure-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white" />
</p>

<h1 align="center">🌉 CloudBridge</h1>
<p align="center"><strong>Seamless data transfer from Oracle Cloud (OCI) to Azure Blob Storage</strong></p>
<p align="center">A modern, interactive web UI built with Streamlit for migrating objects between cloud providers — no CLI needed.</p>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎨 **Premium Dark UI** | Sleek glassmorphism design with gradient accents and smooth interactions |
| 🔐 **Secure Credentials** | Environment-based config (`.env`) — no hardcoded secrets |
| 🔌 **One-Click Connect** | Sidebar forms for OCI & Azure with live connection status badges |
| 📁 **File Selection** | Interactive data table — select individual files or transfer entire buckets |
| ⚡ **Incremental Transfers** | Skips already-transferred files using ETag comparison — safe to re-run |
| 📊 **Live Progress** | Real-time progress bar + color-coded scrollable transfer log |
| 📈 **Transfer Summary** | Dashboard-style metric cards (Transferred / Skipped / Failed / Duration) |
| 🔑 **Flexible Auth** | Upload PEM key via UI or reference a file path — supports both workflows |
| 🗑️ **Optional Source Cleanup** | Toggle to delete files from OCI after successful transfer |

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/cloudbridge.git
cd cloudbridge
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure credentials

Create a `.env` file in the project root:

```env
# OCI
OCI_TENANCY_OCID=ocid1.tenancy.oc1..aaaa...
OCI_USER_OCID=ocid1.user.oc1..aaaa...
OCI_FINGERPRINT=xx:xx:xx:xx:xx:xx:xx:xx
OCI_PRIVATE_KEY_PATH=./your-key.pem
OCI_REGION=ap-mumbai-1

# Azure (Service Principal)
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=your-client-secret
AZURE_SUBSCRIPTION_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

> **Note:** Credentials can also be entered directly in the sidebar UI if you prefer not to use a `.env` file.

### 4. Run the app

```bash
streamlit run app.py
```

---

## 📂 Project Structure

```
cloudbridge/
├── .env                    # Credentials (git-ignored)
├── .gitignore
├── .streamlit/
│   └── config.toml         # Dark theme configuration
├── requirements.txt
├── app.py                  # Streamlit UI — main entry point
├── core/
│   ├── __init__.py
│   ├── oci_client.py       # OCI: auth, bucket & object discovery
│   ├── azure_client.py     # Azure: auth, storage account & container mgmt
│   └── transfer.py         # Incremental transfer engine
└── README.md
```

---

## 🖥️ How It Works

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│  OCI Object  │  ────►  │  CloudBridge  │  ────►  │  Azure Blob  │
│   Storage    │ download│   (Streamlit) │  upload │   Storage    │
└──────────────┘         └──────────────┘         └──────────────┘
```

1. **Connect** — Enter OCI & Azure credentials in the sidebar and click Connect
2. **Select Source** — Pick an OCI bucket from the dropdown
3. **Select Destination** — Choose an Azure storage account & container (or create a new one)
4. **Pick Files** — Use the interactive table to select files, or transfer the whole bucket
5. **Transfer** — Hit Start and watch the live progress with per-file status updates
6. **Review** — See the summary dashboard with transfer stats

---

## 🔧 Tech Stack

- **Frontend:** [Streamlit](https://streamlit.io/) — interactive Python web framework
- **OCI SDK:** [oci-python-sdk](https://github.com/oracle/oci-python-sdk) — Oracle Cloud Infrastructure
- **Azure SDK:** [azure-storage-blob](https://github.com/Azure/azure-sdk-for-python) + [azure-identity](https://github.com/Azure/azure-sdk-for-python)
- **Config:** [python-dotenv](https://github.com/theskumar/python-dotenv) — secure env-based credential management

---

## 🛣️ Roadmap

- [ ] **AWS S3 Support** — Add Amazon S3 as a source/destination
- [ ] **GCP Cloud Storage** — Add Google Cloud Storage support
- [ ] **Bi-directional Transfers** — Azure → OCI, cross-cloud transfers
- [ ] **Transfer History** — Persistent log of all past transfers
- [ ] **Scheduled Transfers** — Cron-like scheduled sync jobs
- [ ] **Large File Chunking** — Multipart upload/download for files > 100 MB

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).

---

<p align="center">
  Built with ❤️ for seamless multi-cloud data migration
</p>
