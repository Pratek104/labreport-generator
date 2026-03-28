/**
 * Lab Report Generator - Frontend Application
 * Handles UI interactions, API calls, and document preview
 */

class LabReportApp {
    constructor() {
        this.sessionId = null;
        this.topics = [];
        this.currentTopicIndex = -1;
        this.isLocked = true;
        this.isGenerating = false;

        this.initElements();
        this.bindEvents();
        this.updateUI();
    }

    // ===== Initialize DOM Elements =====
    initElements() {
        // Buttons
        this.generateBtn = document.getElementById('generateBtn');
        this.newDocBtn = document.getElementById('newDocBtn');
        this.downloadDocxBtn = document.getElementById('downloadDocxBtn');
        this.downloadPdfBtn = document.getElementById('downloadPdfBtn');
        this.addNewTopicBtn = document.getElementById('addNewTopicBtn');
        this.lockToggle = document.getElementById('lockToggle');

        // Inputs
        this.topicInput = document.getElementById('topicInput');

        // Display elements
        this.topicCount = document.getElementById('topicCount');
        this.topicsList = document.getElementById('topicsList');
        this.emptyState = document.getElementById('emptyState');
        this.addTopicSection = document.getElementById('addTopicSection');
        this.documentPreview = document.getElementById('documentPreview');
        this.previewEmpty = document.getElementById('previewEmpty');
        this.documentPaper = document.getElementById('documentPaper');
        this.lockIcon = document.getElementById('lockIcon');
        this.lockText = document.getElementById('lockText');
        this.statusText = document.getElementById('statusText');
        this.sessionInfo = document.getElementById('sessionInfo');
        this.toastContainer = document.getElementById('toastContainer');
    }

    // ===== Event Bindings =====
    bindEvents() {
        this.generateBtn.addEventListener('click', () => this.generateTopic());
        this.newDocBtn.addEventListener('click', () => this.newDocument());
        this.downloadDocxBtn.addEventListener('click', () => this.downloadDocx());
        this.downloadPdfBtn.addEventListener('click', () => this.downloadPdf());
        this.addNewTopicBtn.addEventListener('click', () => this.showTopicInput());
        this.lockToggle.addEventListener('click', () => this.toggleLock());

        // Enter key to generate
        this.topicInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.generateTopic();
            }
        });
    }

    // ===== API Calls =====
    async generateTopic() {
        const topic = this.topicInput.value.trim();
        
        if (!topic) {
            this.showToast('Please enter a topic', 'error');
            return;
        }

        if (this.isGenerating) return;

        this.isGenerating = true;
        this.setGeneratingState(true);
        this.setStatus('Generating lab report...');

        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    topic: topic,
                    session_id: this.sessionId
                })
            });

            if (!response.ok) {
                try {
                    const error = await response.json();
                    throw new Error(error.detail || 'Failed to generate topic');
                } catch (e) {
                    throw new Error(`Server error: ${response.status} ${response.statusText}`);
                }
            }

            const data = await response.json();
            
            this.sessionId = data.session_id;
            this.topics = [...this.topics, data.content];
            this.currentTopicIndex = this.topics.length - 1;

            this.topicInput.value = '';
            this.updateUI();
            this.renderPreview();
            this.showToast('Lab report generated successfully!', 'success');
            this.setStatus('Ready');

        } catch (error) {
            console.error('Generate error:', error);
            this.showToast(error.message, 'error');
            this.setStatus('Error generating report');
        } finally {
            this.isGenerating = false;
            this.setGeneratingState(false);
        }
    }

    async saveEdit(topicIndex, field, value) {
        if (!this.sessionId) return;

        try {
            const response = await fetch('/api/edit', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    topic_index: topicIndex,
                    field: field,
                    value: value
                })
            });

            if (!response.ok) {
                throw new Error('Failed to save edit');
            }

            const data = await response.json();
            this.topics[topicIndex] = data.content;
            this.showToast('Changes saved', 'success');

        } catch (error) {
            console.error('Save error:', error);
            this.showToast('Failed to save changes', 'error');
        }
    }

    async downloadDocx() {
        if (!this.sessionId || this.topics.length === 0) {
            this.showToast('No document to download', 'error');
            return;
        }

        this.setStatus('Preparing DOCX download...');

        try {
            const response = await fetch(`/api/download/docx/${this.sessionId}`);
            
            if (!response.ok) {
                throw new Error('Failed to download document');
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `lab_report_${this.sessionId.substring(0, 8)}.docx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            a.remove();

            this.showToast('Document downloaded successfully!', 'success');
            this.setStatus('Ready');

        } catch (error) {
            console.error('Download error:', error);
            this.showToast(error.message, 'error');
            this.setStatus('Download failed');
        }
    }

    async downloadPdf() {
        if (!this.sessionId || this.topics.length === 0) {
            this.showToast('No document to download', 'error');
            return;
        }

        this.setStatus('Preparing PDF download...');

        try {
            const response = await fetch(`/api/download/pdf/${this.sessionId}`);
            
            if (!response.ok) {
                try {
                    const error = await response.json();
                    throw new Error(error.detail || 'Failed to download PDF');
                } catch (e) {
                    throw new Error(`Server error: ${response.status} ${response.statusText}`);
                }
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `lab_report_${this.sessionId.substring(0, 8)}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            a.remove();

            this.showToast('PDF downloaded successfully!', 'success');
            this.setStatus('Ready');

        } catch (error) {
            console.error('PDF error:', error);
            this.showToast(error.message, 'error');
            this.setStatus('PDF generation failed - try DOCX');
        }
    }

    // ===== UI Updates =====
    updateUI() {
        const hasTopics = this.topics.length > 0;

        // Update topic count
        this.topicCount.textContent = `${this.topics.length} topic${this.topics.length !== 1 ? 's' : ''}`;

        // Toggle empty state
        this.emptyState.style.display = hasTopics ? 'none' : 'flex';

        // Toggle add topic section
        this.addTopicSection.style.display = hasTopics ? 'block' : 'none';

        // Toggle download buttons
        this.downloadDocxBtn.disabled = !hasTopics;
        this.downloadPdfBtn.disabled = !hasTopics;

        // Update session info
        this.sessionInfo.textContent = this.sessionId 
            ? `Session: ${this.sessionId.substring(0, 8)}...` 
            : 'Session: Not started';

        // Render topics list
        this.renderTopicsList();
    }

    renderTopicsList() {
        // Clear existing topic cards (keep empty state)
        const existingCards = this.topicsList.querySelectorAll('.topic-card');
        existingCards.forEach(card => card.remove());

        this.topics.forEach((topic, index) => {
            const card = document.createElement('div');
            card.className = `topic-card ${index === this.currentTopicIndex ? 'active' : ''}`;
            card.innerHTML = `
                <div class="topic-card-header">
                    <span class="topic-number">${index + 1}</span>
                    <span class="topic-title">${this.escapeHtml(topic.topic)}</span>
                </div>
            `;
            card.addEventListener('click', () => this.selectTopic(index));
            this.topicsList.appendChild(card);
        });
    }

    renderPreview() {
        if (this.topics.length === 0) {
            this.previewEmpty.style.display = 'flex';
            this.documentPaper.style.display = 'none';
            return;
        }

        this.previewEmpty.style.display = 'none';
        this.documentPaper.style.display = 'block';

        let html = '';

        this.topics.forEach((topic, index) => {
            html += `
                <div class="doc-page" data-topic-index="${index}">
                    <h1 class="doc-header editable" data-field="topic" contenteditable="${!this.isLocked}">
                        TOPIC: ${this.escapeHtml(topic.topic)}
                    </h1>

                    <h2 class="doc-subheader">1. OBJECTIVE</h2>
                    <ul class="doc-list editable" data-field="objective" contenteditable="${!this.isLocked}">
                        ${(topic.objective || []).map(obj => `<li>${this.escapeHtml(obj)}</li>`).join('')}
                    </ul>

                    <h2 class="doc-subheader">2. THEORY</h2>
                    <p class="doc-paragraph editable" data-field="theory" contenteditable="${!this.isLocked}">
                        ${this.escapeHtml(topic.theory)}
                    </p>

                    <h2 class="doc-subheader">3. IMPLEMENTATION</h2>
                    <pre class="doc-code editable" data-field="implementation" contenteditable="${!this.isLocked}">${this.escapeHtml(topic.implementation)}</pre>

                    <h2 class="doc-subheader">4. OUTPUT</h2>
                    ${topic.output_image 
                        ? `<img src="${topic.output_image}" alt="Output" style="max-width: 100%; border-radius: 8px;">`
                        : `<div class="doc-output-placeholder">
                            <span>📷</span>
                            <p>Screenshot will be added here</p>
                            ${!this.isLocked ? '<button class="btn btn-secondary" onclick="app.addImage(' + index + ')">Add Image</button>' : ''}
                          </div>`
                    }

                    <h2 class="doc-subheader">5. CONCLUSION</h2>
                    <p class="doc-paragraph editable" data-field="conclusion" contenteditable="${!this.isLocked}">
                        ${this.escapeHtml(topic.conclusion)}
                    </p>
                </div>
            `;
        });

        this.documentPaper.innerHTML = html;

        // Add blur event listeners for saving edits
        if (!this.isLocked) {
            this.documentPaper.querySelectorAll('.editable').forEach(el => {
                el.addEventListener('blur', (e) => this.handleEdit(e));
            });
        }
    }

    handleEdit(event) {
        const el = event.target;
        const field = el.dataset.field;
        const topicIndex = parseInt(el.closest('.doc-page').dataset.topicIndex);

        let value;
        if (field === 'objective') {
            value = Array.from(el.querySelectorAll('li')).map(li => li.textContent.trim());
        } else if (field === 'topic') {
            value = el.textContent.replace('TOPIC:', '').trim();
        } else {
            value = el.textContent.trim();
        }

        this.topics[topicIndex][field] = value;
        this.saveEdit(topicIndex, field, value);
    }

    selectTopic(index) {
        this.currentTopicIndex = index;
        this.updateUI();
        
        // Scroll to topic in preview
        const topicPage = this.documentPaper.querySelector(`[data-topic-index="${index}"]`);
        if (topicPage) {
            topicPage.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    toggleLock() {
        this.isLocked = !this.isLocked;
        this.lockIcon.textContent = this.isLocked ? '🔒' : '🔓';
        this.lockText.textContent = this.isLocked ? 'Locked' : 'Unlocked';
        this.renderPreview();
        this.showToast(this.isLocked ? 'Preview locked' : 'Edit mode enabled', 'info');
    }

    showTopicInput() {
        this.topicInput.focus();
        this.topicInput.scrollIntoView({ behavior: 'smooth' });
    }

    newDocument() {
        if (this.topics.length > 0) {
            if (!confirm('Start a new document? Current progress will be lost.')) {
                return;
            }
        }

        this.sessionId = null;
        this.topics = [];
        this.currentTopicIndex = -1;
        this.isLocked = true;
        this.topicInput.value = '';

        this.updateUI();
        this.renderPreview();
        this.showToast('New document started', 'info');
        this.setStatus('Ready');
    }

    addImage(topicIndex) {
        // Create file input
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        input.onchange = (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (event) => {
                    this.topics[topicIndex].output_image = event.target.result;
                    this.saveEdit(topicIndex, 'output_image', event.target.result);
                    this.renderPreview();
                };
                reader.readAsDataURL(file);
            }
        };
        input.click();
    }

    // ===== Helper Methods =====
    setGeneratingState(isGenerating) {
        const btnText = this.generateBtn.querySelector('.btn-text');
        const btnLoading = this.generateBtn.querySelector('.btn-loading');
        const btnIcon = this.generateBtn.querySelector('.btn-icon');

        if (isGenerating) {
            btnText.style.display = 'none';
            btnIcon.style.display = 'none';
            btnLoading.style.display = 'inline-flex';
            this.generateBtn.disabled = true;
        } else {
            btnText.style.display = 'inline';
            btnIcon.style.display = 'inline';
            btnLoading.style.display = 'none';
            this.generateBtn.disabled = false;
        }
    }

    setStatus(message) {
        this.statusText.textContent = message;
    }

    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icons = {
            success: '✅',
            error: '❌',
            info: 'ℹ️'
        };

        toast.innerHTML = `
            <span class="toast-icon">${icons[type]}</span>
            <span class="toast-message">${message}</span>
        `;

        this.toastContainer.appendChild(toast);

        // Auto-remove after 4 seconds
        setTimeout(() => {
            toast.style.animation = 'slideIn 0.3s ease reverse';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize app when DOM is ready
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new LabReportApp();
});
