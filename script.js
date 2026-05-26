document.getElementById('csvFile').setAttribute('accept', '.csv,.json,.xlsx,.xls');

const scriptInput = document.getElementById('dslScript');
const downloadLink = document.getElementById('downloadLink');
const outputDiv = document.getElementById('output');

let currentFilePreviewData = [];
let processedPreviewData = [];
let showingProcessed = false;

function formatResult(result) {
    if (!result) return '';
    if (result.type === 'table') return 'Command result is available in the preview pane.';
    if (result.type === 'value') {
        if (typeof result.value === 'string') return result.value;
        return JSON.stringify(result.value, null, 2);
    }
    return '';
}

function renderTable(data, container) {
    if (!data || !Array.isArray(data) || data.length === 0) {
        container.innerHTML = '<div style="color:#888;font-size:1em;padding:20px;">No data to display.</div>';
        return;
    }
    let html = '<table><thead><tr>';
    Object.keys(data[0]).forEach(col => {
        html += `<th>${col}</th>`;
    });
    html += '</tr></thead><tbody>';
    data.slice(0, 50).forEach(row => {
        html += '<tr>';
        Object.values(row).forEach(val => {
            html += `<td>${val === null ? '' : val}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody></table>';
    container.innerHTML = html;
}

function updatePreview() {
    const previewTitle = document.querySelector('.panel--preview .panel-title span');
    const previewTable = document.getElementById('previewTable');
    if (showingProcessed) {
        if (previewTitle) previewTitle.textContent = 'Processed Preview';
        renderTable(processedPreviewData, previewTable);
    } else {
        if (previewTitle) previewTitle.textContent = 'Current File Preview';
        renderTable(currentFilePreviewData, previewTable);
    }
}

document.getElementById('togglePreviewBtn').addEventListener('click', function() {
    showingProcessed = !showingProcessed;
    updatePreview();
    this.innerHTML = showingProcessed ? 
        `<svg viewBox="0 0 16 16" fill="none"><path d="M2 8s2-4 6-4 6 4 6 4-2 4-6 4-6-4-6-4z" stroke="currentColor" stroke-width="1.4" /><circle cx="8" cy="8" r="2" fill="currentColor" /></svg> Show Original` : 
        `<svg viewBox="0 0 16 16" fill="none"><path d="M2 8s2-4 6-4 6 4 6 4-2 4-6 4-6-4-6-4z" stroke="currentColor" stroke-width="1.4" /><circle cx="8" cy="8" r="2" fill="currentColor" /></svg> Show Processed`;
});


document.getElementById('csvFile').addEventListener('change', function(e) {
    const file = e.target.files[0];
    const fileInfo = document.getElementById('fileInfo');
    const statusText = document.getElementById('statusText');
    
    if (!file) {
        if (fileInfo) fileInfo.style.display = 'none';
        currentFilePreviewData = [];
        updatePreview();
        return;
    }

    
    if (fileInfo) {
        fileInfo.style.display = 'block';
        fileInfo.innerHTML = `<strong>Selected:</strong> ${file.name} (${(file.size / 1024).toFixed(1)} KB) — <span style="color:#4CAF50;font-weight:600;">Uploaded & Ready</span>`;
    }
    if (statusText) {
        statusText.innerHTML = `<svg viewBox="0 0 10 10" fill="none"><circle cx="5" cy="5" r="4" fill="#4CAF50" /></svg> Ready: ${file.name}`;
    }

    const ext = file.name.split('.').pop().toLowerCase();
    const reader = new FileReader();

    reader.onload = function(evt) {
        try {
            const text = evt.target.result;
            if (ext === 'json') {
                const json = JSON.parse(text);
                let data = Array.isArray(json) ? json : (json.data || [json]);
                currentFilePreviewData = Array.isArray(data) ? data.slice(0, 50) : [data];
            } else if (['csv', 'txt'].includes(ext)) {
                const lines = text.split(/\r?\n/).filter(line => line.trim().length > 0);
                if (lines.length === 0) throw new Error("File is empty.");

                
                const firstLine = lines[0];
                const delimiters = [',', ';', '\t', '|'];
                let delimiter = ',';
                let maxCols = -1;
                delimiters.forEach(d => {
                    const count = firstLine.split(d).length;
                    if (count > maxCols) { maxCols = count; delimiter = d; }
                });

                const headers = lines[0].split(delimiter).map(h => h.trim().replace(/^["']|["']$/g, ''));
                currentFilePreviewData = lines.slice(1, 51).map(row => {
                    const values = row.split(delimiter);
                    const obj = {};
                    headers.forEach((h, i) => {
                        let val = values[i] !== undefined ? values[i].trim().replace(/^["']|["']$/g, '') : '';
                        obj[h || `col_${i+1}`] = val;
                    });
                    return obj;
                });
            } else {
                currentFilePreviewData = []; // No preview for Excel yet
            }
            showingProcessed = false;
            updatePreview();
        } catch (err) {
            console.error("Preview Error:", err);
            document.getElementById('previewTable').innerHTML = `<div style="color:#ff6b6b;padding:20px;">Preview Error: ${err.message}</div>`;
        }
    };
    
    if (['csv', 'txt', 'json'].includes(ext)) {
        reader.readAsText(file);
    } else {
        currentFilePreviewData = [];
        updatePreview();
    }
});

function renderPreviewTable(data) {
    processedPreviewData = data || [];
    showingProcessed = true;
    updatePreview();
    const toggleBtn = document.getElementById('togglePreviewBtn');
    if (toggleBtn) {
        toggleBtn.innerHTML = `<svg viewBox="0 0 16 16" fill="none"><path d="M2 8s2-4 6-4 6 4 6 4-2 4-6 4-6-4-6-4z" stroke="currentColor" stroke-width="1.4" /><circle cx="8" cy="8" r="2" fill="currentColor" /></svg> Show Original`;
    }
}

document.getElementById('runButton').addEventListener('click', async function() {
    const fileInput = document.getElementById('csvFile');
    let errorDiv = document.getElementById('error-message');
    if (!errorDiv) {
        errorDiv = document.createElement('div');
        errorDiv.id = 'error-message';
        errorDiv.className = 'console-error';
        document.getElementById('consoleWrapper').appendChild(errorDiv);
    }

    errorDiv.style.display = 'none';
    outputDiv.textContent = '';

    if (!fileInput.files.length) {
        errorDiv.textContent = 'Please upload a file first.';
        errorDiv.style.display = 'block';
        return;
    }
    if (!scriptInput.value.trim()) {
        errorDiv.textContent = 'Please enter a DSL script.';
        errorDiv.style.display = 'block';
        return;
    }

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('script', scriptInput.value);

    // Show loading state
    const loadingOverlay = document.getElementById('loadingOverlay');
    if (loadingOverlay) loadingOverlay.style.display = 'flex';

    try {
        const response = await fetch('/run-script', {
            method: 'POST',
            body: formData
        });
        const text = await response.text();
        let result;
        try {
            result = JSON.parse(text);
        } catch (jsonErr) {
            // Handle common Python non-JSON values
            const safeText = text.replace(/\bNaN\b/g, 'null').replace(/\bInfinity\b/g, 'null');
            result = JSON.parse(safeText);
        }

        if (result.filename) {
            downloadLink.href = `/download/${result.filename}`;
            downloadLink.style.display = 'inline-flex';
        }

        if (result.error) {
            throw new Error(result.error);
        }

        const resultMessage = formatResult(result.result);
        outputDiv.textContent = resultMessage ? `${result.message || 'Complete'}\n${resultMessage}` : (result.message || 'Complete');

        if (result.result && result.result.type === 'table' && result.result.preview) {
            renderPreviewTable(result.result.preview);
        } else if (result.preview) {
            renderPreviewTable(result.preview);
        }
    } catch (err) {
        errorDiv.textContent = `Error: ${err.message}`;
        errorDiv.style.display = 'block';
        console.error('Execution Error:', err);
    } finally {
        if (loadingOverlay) loadingOverlay.style.display = 'none';
    }
});

document.getElementById('clearButton').addEventListener('click', function() {
    document.getElementById('csvFile').value = '';
    scriptInput.value = "DROP 'column_name';\nRENAME 'old' TO 'new';";
    updateLineNumbers();
    downloadLink.style.display = 'none';
    outputDiv.textContent = '';
    processedPreviewData = [];
    currentFilePreviewData = [];
    showingProcessed = false;
    updatePreview();
    const fileInfo = document.getElementById('fileInfo');
    if (fileInfo) fileInfo.style.display = 'none';
    const statusText = document.getElementById('statusText');
    if (statusText) statusText.innerHTML = '<svg viewBox="0 0 10 10" fill="none"><circle cx="5" cy="5" r="4" fill="currentColor" /></svg> Ready';
});

function updateLineNumbers() {
    const lines = scriptInput.value.split('\n').length;
    const lineNumbers = document.getElementById('lineNumbers');
    if (lineNumbers) {
        lineNumbers.innerHTML = Array.from({ length: lines || 1 }, (_, i) => i + 1).join('\n');
    }
}

document.getElementById('sampleButton').addEventListener('click', function() {
    scriptInput.value = "DROP 'column_name';\nRENAME 'old' TO 'new';";
    localStorage.setItem('dslScript', scriptInput.value);
    updateLineNumbers();
});

document.getElementById('dslRefButton').addEventListener('click', () => document.getElementById('dslRefModal').style.display = 'flex');
document.getElementById('closeDslRef').addEventListener('click', () => document.getElementById('dslRefModal').style.display = 'none');



scriptInput.addEventListener('input', () => {
    localStorage.setItem('dslScript', scriptInput.value);
    updateLineNumbers();
});

// Sync scroll between textarea and line numbers
scriptInput.addEventListener('scroll', () => {
    const lineNumbers = document.getElementById('lineNumbers');
    if (lineNumbers) {
        lineNumbers.scrollTop = scriptInput.scrollTop;
    }
});

window.addEventListener('DOMContentLoaded', function() {
    // We always show the default sample on load as requested by the user,
    // overriding the 'show last command' behavior.
    scriptInput.value = "DROP 'column_name';\nRENAME 'old' TO 'new';";
    updateLineNumbers();
    updatePreview();
});
