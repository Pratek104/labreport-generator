# 🧪 Lab Report Generator

A powerful AI-powered lab report generator that creates professional Word documents using Groq's AI models.

## ✨ Features

- 🤖 **AI-Powered**: Uses Groq API with `moonshotai/kimi-k2-instruct-0905` model
- 📄 **Word Output**: Generates professionally formatted `.docx` files
- 🔐 **Secure**: API keys stored in `.env` file
- 🖥️ **CLI & Interactive**: Use command-line arguments or interactive prompts
- 📊 **Structured Reports**: Topic, Objectives, Theory, Implementation, Output, Conclusion

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

Edit the `.env` file and add your Groq API key:

```env
GROQ_API_KEY=your_actual_groq_api_key_here
```

> 💡 Get your free API key from [Groq Console](https://console.groq.com/)

### 3. Generate a Lab Report

**Interactive Mode:**
```bash
python lab_report_generator.py
```

**Command Line Mode:**
```bash
python lab_report_generator.py --prompt "Create a lab report on bubble sort algorithm in Java"
```

**With Custom Output File:**
```bash
python lab_report_generator.py --prompt "Binary search implementation" --file "binary_search_report.docx"
```

## 📋 Command Line Options

| Option | Description |
|--------|-------------|
| `--api` | Your Groq API key (optional if set in .env) |
| `--prompt` | Prompt for generating the lab report |
| `--file` | Output file name (default: lab_report.docx) |

## 📁 Project Structure

```
lab_report_generator/
├── .env                    # Your API key (keep secret!)
├── .env.example            # Template for .env file
├── .gitignore              # Git ignore rules
├── lab_report_generator.py # Main script
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## 📖 Generated Report Structure

The generated lab report includes:

1. **Topic** - The main title of the lab report
2. **Objective** - List of objectives as bullet points
3. **Theory** - Detailed theoretical background
4. **Implementation** - Code with proper formatting
5. **Output** - Placeholder for screenshots
6. **Conclusion** - Summary of the lab work

## 🔧 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Your Groq API key | Required |
| `DEFAULT_OUTPUT_FILE` | Default output filename | `lab_report.docx` |

## 📝 Example Prompts

- "Create a lab report on implementing bubble sort in Java"
- "Generate a lab report about binary search tree operations"
- "Write a lab report on stack implementation using linked list"
- "Create a lab report demonstrating polymorphism in OOP with Java"

## 🛠️ Troubleshooting

### API Key Error
Make sure your `.env` file contains a valid API key:
```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
```

### JSON Parse Error
If you get a JSON parsing error, try rephrasing your prompt to be more specific.

### Module Not Found
Install all dependencies:
```bash
pip install -r requirements.txt
```

## 📄 License

MIT License - Feel free to use and modify!
