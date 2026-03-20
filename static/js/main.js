/**
 * ResumeBot — Frontend Interactions
 * Drag-drop upload, loading spinners, score rings, CSV export
 */

// ─── Upload Page ────────────────────────────────────────────────────────────
function initUploadPage() {
    const zone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('file-input');
    const fileList = document.getElementById('file-list');
    const fileItems = document.getElementById('file-items');
    const uploadActions = document.getElementById('upload-actions');
    const uploadBtn = document.getElementById('upload-btn');
    const processing = document.getElementById('processing');
    const uploadResults = document.getElementById('upload-results');
    const resultItems = document.getElementById('result-items');
    const uploadMoreBtn = document.getElementById('upload-more-btn');
    const providerSelect = document.getElementById('llm-provider');

    if (!zone) return;

    let selectedFiles = [];

    // Click to browse
    zone.addEventListener('click', () => fileInput.click());

    // File input change
    fileInput.addEventListener('change', (e) => {
        addFiles(Array.from(e.target.files));
    });

    // Drag events
    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.classList.add('drag-over');
    });

    zone.addEventListener('dragleave', () => {
        zone.classList.remove('drag-over');
    });

    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        addFiles(Array.from(e.dataTransfer.files));
    });

    function addFiles(files) {
        for (const f of files) {
            const ext = f.name.split('.').pop().toLowerCase();
            if (['pdf', 'docx', 'txt'].includes(ext)) {
                selectedFiles.push(f);
            }
        }
        renderFileList();
    }

    function renderFileList() {
        if (selectedFiles.length === 0) {
            fileList.style.display = 'none';
            uploadActions.style.display = 'none';
            return;
        }
        fileList.style.display = 'block';
        uploadActions.style.display = 'block';
        fileItems.innerHTML = '';
        selectedFiles.forEach((f, i) => {
            const li = document.createElement('li');
            const size = (f.size / 1024).toFixed(1);
            li.innerHTML = `
                <span>📄 ${f.name}</span>
                <span class="file-size">${size} KB</span>
            `;
            fileItems.appendChild(li);
        });
    }

    // Upload button
    uploadBtn.addEventListener('click', async () => {
        if (selectedFiles.length === 0) return;

        const jobId = uploadBtn.dataset.jobId;
        const formData = new FormData();
        selectedFiles.forEach(f => formData.append('files', f));

        // Include selected LLM provider
        if (providerSelect) formData.append('provider', providerSelect.value);

        // Show processing
        zone.style.display = 'none';
        fileList.style.display = 'none';
        uploadActions.style.display = 'none';
        processing.style.display = 'block';

        try {
            const response = await fetch(`/upload/${jobId}`, {
                method: 'POST',
                body: formData,
            });

            const data = await response.json();
            processing.style.display = 'none';
            uploadResults.style.display = 'block';

            resultItems.innerHTML = '';
            data.results.forEach(r => {
                const li = document.createElement('li');
                let icon = '✅';
                let extra = '';
                if (r.status === 'error') {
                    icon = '❌';
                    extra = ` — ${r.message}`;
                } else if (r.status === 'warning') {
                    icon = '⚠️';
                    extra = ` — ${r.message}`;
                } else {
                    const method = r.parse_method === 'llm' ? '🤖 AI' : '🔤 NLP';
                    extra = ` — Score: ${r.total_score} (${r.result_status}) [${method}]`;
                    if (r.parse_note) {
                        extra += `<br><span class="parse-note">⚠️ ${r.parse_note} — parsed with NLP fallback</span>`;
                    }
                }
                li.innerHTML = `
                    <span class="result-icon">${icon}</span>
                    <span>${r.file}${extra}</span>
                `;
                resultItems.appendChild(li);
            });
        } catch (err) {
            processing.style.display = 'none';
            zone.style.display = 'block';
            alert('Upload failed. Please try again.');
            console.error(err);
        }
    });

    // Upload more button
    if (uploadMoreBtn) {
        uploadMoreBtn.addEventListener('click', () => {
            selectedFiles = [];
            uploadResults.style.display = 'none';
            zone.style.display = 'block';
            fileInput.value = '';
        });
    }
}

// ─── Score Rings (candidate detail page) ────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.score-ring').forEach(ring => {
        const score = parseFloat(ring.dataset.score) || 0;
        const color = ring.dataset.color || '#6366f1';
        ring.style.setProperty('--pct', score);
        ring.style.background = `conic-gradient(${color} ${score}%, var(--bg-secondary) 0)`;
    });
});
