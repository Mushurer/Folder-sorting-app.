// Document Manager JavaScript Functions

let isDarkMode = false;

// Dark mode toggle functionality
function toggleDarkMode() {
    isDarkMode = !isDarkMode;
    document.body.classList.toggle('dark-mode', isDarkMode);
    
    const toggle = document.querySelector('.dark-mode-toggle');
    toggle.innerHTML = isDarkMode ? '<i class="fas fa-sun"></i>' : '<i class="fas fa-moon"></i>';
    
    // Save preference
    localStorage.setItem('darkMode', isDarkMode);
}

// Load dark mode preference
document.addEventListener('DOMContentLoaded', function() {
    const savedMode = localStorage.getItem('darkMode');
    if (savedMode === 'true') {
        toggleDarkMode();
    }
});

// Instructions modal functionality
document.getElementById('instructions-button').addEventListener('click', function() {
    document.getElementById('instructions-modal').style.display = 'block';
});

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Close modal when clicking outside
window.addEventListener('click', function(event) {
    const modal = document.getElementById('instructions-modal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
});

// Show/hide manual steps
document.getElementById('show-manual-steps').addEventListener('click', function() {
    const manualSteps = document.getElementById('manual-steps');
    const isHidden = manualSteps.style.display === 'none';
    manualSteps.style.display = isHidden ? 'block' : 'none';
    this.innerHTML = isHidden ? 
        '<i class="fas fa-eye-slash mr-2"></i>Hide Manual Step-by-Step Process' :
        '<i class="fas fa-cog mr-2"></i>Show Manual Step-by-Step Process';
});

// Streamlined process all form handling
document.getElementById('process-all-form').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const loadingDiv = document.getElementById('process-all-loading');
    const messageDiv = document.getElementById('process-all-message');
    
    loadingDiv.style.display = 'block';
    messageDiv.style.display = 'none';
    
    fetch('/process-all', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        loadingDiv.style.display = 'none';
        messageDiv.style.display = 'block';
        
        if (data.error) {
            messageDiv.innerHTML = `<div class="alert alert-error">${data.message}</div>`;
            messageDiv.className = 'mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded';
        } else {
            // Display results
            displayProcessResults(data);
            messageDiv.innerHTML = `<div class="alert alert-success">${data.message}</div>`;
            messageDiv.className = 'mt-4 p-4 bg-green-100 border border-green-400 text-green-700 rounded';
            
            // Show results section
            document.getElementById('results-section').style.display = 'block';
            document.getElementById('results').innerHTML = generateResultsHTML(data);
            document.getElementById('summary-section').style.display = 'block';
            document.getElementById('client-summary').innerHTML = generateClientSummaryHTML(data.client_summary);
        }
    })
    .catch(error => {
        loadingDiv.style.display = 'none';
        messageDiv.style.display = 'block';
        messageDiv.innerHTML = `<div class="alert alert-error">Error processing: ${error.message}</div>`;
        messageDiv.className = 'mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded';
    });
});

// Upload form handling
document.getElementById('upload-form').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const loadingDiv = document.getElementById('upload-loading');
    const messageDiv = document.getElementById('upload-message');
    
    loadingDiv.style.display = 'block';
    messageDiv.style.display = 'none';
    
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => response.text())
    .then(data => {
        loadingDiv.style.display = 'none';
        messageDiv.style.display = 'block';
        messageDiv.innerHTML = `<div class="alert alert-success">${data}</div>`;
        messageDiv.className = 'mt-4 p-4 bg-green-100 border border-green-400 text-green-700 rounded';
    })
    .catch(error => {
        loadingDiv.style.display = 'none';
        messageDiv.style.display = 'block';
        messageDiv.innerHTML = `<div class="alert alert-error">Error uploading file: ${error.message}</div>`;
        messageDiv.className = 'mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded';
    });
});

// Document search form handling
document.getElementById('document-search-form').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const progressSection = document.getElementById('progress-section');
    const resultsSection = document.getElementById('results-section');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
    
    // Show progress section
    progressSection.style.display = 'block';
    resultsSection.style.display = 'none';
    
    // Simulate progress
    let progress = 0;
    const interval = setInterval(() => {
        progress += Math.random() * 15;
        if (progress > 90) progress = 90;
        
        progressBar.style.width = progress + '%';
        progressBar.textContent = Math.round(progress) + '%';
        
        if (progress < 30) {
            progressText.textContent = 'Scanning directories...';
        } else if (progress < 60) {
            progressText.textContent = 'Matching documents...';
        } else {
            progressText.textContent = 'Organizing files...';
        }
    }, 200);
    
    // Convert FormData to JSON
    const data = {};
    formData.forEach((value, key) => {
        if (key === 'disable_exclusions') {
            data[key] = true;
        } else {
            data[key] = value;
        }
    });
    
    fetch('/search-docs', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        clearInterval(interval);
        
        // Complete progress
        progressBar.style.width = '100%';
        progressBar.textContent = '100%';
        progressText.textContent = 'Complete!';
        
        setTimeout(() => {
            progressSection.style.display = 'none';
            displayResults(result);
        }, 500);
    })
    .catch(error => {
        clearInterval(interval);
        progressSection.style.display = 'none';
        
        const resultsDiv = document.getElementById('results');
        resultsDiv.innerHTML = `
            <div class="p-4 bg-red-100 border border-red-400 text-red-700 rounded">
                <strong>Error:</strong> ${error.message}
            </div>
        `;
        resultsSection.style.display = 'block';
    });
});

function displayResults(result) {
    const resultsDiv = document.getElementById('results');
    const summarySection = document.getElementById('summary-section');
    const clientSummaryDiv = document.getElementById('client-summary');
    
    if (result.error) {
        resultsDiv.innerHTML = `
            <div class="p-4 bg-red-100 border border-red-400 text-red-700 rounded">
                <strong>Error:</strong> ${result.message}
            </div>
        `;
    } else {
        resultsDiv.innerHTML = `
            <div class="p-4 bg-green-100 border border-green-400 text-green-700 rounded">
                <h4 class="font-semibold mb-2">
                    <i class="fas fa-check-circle mr-2"></i>
                    Processing Complete!
                </h4>
                <div class="grid md:grid-cols-2 gap-4 mt-4">
                    <div>
                        <p><strong>Folders Processed:</strong> ${result.folders_processed}</p>
                        <p><strong>Files Copied:</strong> ${result.files_copied}</p>
                    </div>
                    <div>
                        <p><strong>Total Size:</strong> ${result.total_size}</p>
                        <p><strong>Empty Folders:</strong> ${result.empty_folders.length}</p>
                    </div>
                </div>
            </div>
        `;
        
        // Display client summary
        if (result.client_summary && result.client_summary.length > 0) {
            let summaryHTML = '';
            result.client_summary.forEach(client => {
                const statusClass = client.is_empty ? 'status-empty' : 'status-complete';
                const statusIcon = client.is_empty ? 'fas fa-exclamation-triangle' : 'fas fa-check-circle';
                
                summaryHTML += `
                    <div class="card p-4">
                        <div class="flex justify-between items-start mb-2">
                            <h4 class="font-semibold text-lg">${client.client_name}</h4>
                            <span class="status-badge ${statusClass}">
                                <i class="${statusIcon} mr-1"></i>
                                ${client.is_empty ? 'Empty' : 'Complete'}
                            </span>
                        </div>
                        <p class="text-sm text-gray-600 mb-2">EC: ${client.ec_number}</p>
                        <div class="grid grid-cols-2 gap-4 text-sm">
                            <div>
                                <strong>Files Found:</strong> ${client.files_found}
                            </div>
                            <div>
                                <strong>Total Files:</strong> ${client.total_files}
                            </div>
                        </div>
                        ${client.documents.length > 0 ? `
                            <div class="mt-3">
                                <strong class="text-sm">Sample Documents:</strong>
                                <ul class="text-xs text-gray-600 mt-1">
                                    ${client.documents.map(doc => `<li>• ${doc}</li>`).join('')}
                                </ul>
                            </div>
                        ` : ''}
                    </div>
                `;
            });
            
            clientSummaryDiv.innerHTML = summaryHTML;
            summarySection.style.display = 'block';
        }
    }
    
    document.getElementById('results-section').style.display = 'block';
    document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });
}

// Export functionality
document.getElementById('export-zip').addEventListener('click', function() {
    downloadZipExport();
});

document.getElementById('export-excel').addEventListener('click', function() {
    downloadExcelReport();
});

function downloadZipExport() {
    const loadingSpinner = '<div class="loading-spinner inline-block mr-2"></div>';
    const exportBtn = document.getElementById('export-zip');
    const originalHTML = exportBtn.innerHTML;
    
    exportBtn.innerHTML = loadingSpinner + 'Creating ZIP...';
    exportBtn.disabled = true;
    
    fetch('/export-zip', {
        method: 'POST'
    })
    .then(response => {
        if (response.ok) {
            return response.blob();
        }
        throw new Error('Failed to create ZIP file');
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `KYC_Documents_${new Date().toISOString().split('T')[0]}.zip`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        exportBtn.innerHTML = originalHTML;
        exportBtn.disabled = false;
    })
    .catch(error => {
        alert('Error creating ZIP file: ' + error.message);
        exportBtn.innerHTML = originalHTML;
        exportBtn.disabled = false;
    });
}

function downloadExcelReport() {
    const loadingSpinner = '<div class="loading-spinner inline-block mr-2"></div>';
    const exportBtn = document.getElementById('export-excel');
    const originalHTML = exportBtn.innerHTML;
    
    exportBtn.innerHTML = loadingSpinner + 'Creating Excel...';
    exportBtn.disabled = true;
    
    fetch('/export-excel', {
        method: 'POST'
    })
    .then(response => {
        if (response.ok) {
            return response.blob();
        }
        throw new Error('Failed to create Excel report');
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `KYC_Processing_Report_${new Date().toISOString().split('T')[0]}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        exportBtn.innerHTML = originalHTML;
        exportBtn.disabled = false;
    })
    .catch(error => {
        alert('Error creating Excel report: ' + error.message);
        exportBtn.innerHTML = originalHTML;
        exportBtn.disabled = false;
    });
}

function displayProcessResults(data) {
    console.log('Processing completed:', data);
}

function generateResultsHTML(data) {
    return `
        <div class="grid md:grid-cols-3 gap-4 mb-4">
            <div class="bg-blue-50 p-4 rounded-lg text-center">
                <div class="text-2xl font-bold text-blue-600">${data.folders_processed}</div>
                <div class="text-sm text-blue-800">Client Folders</div>
            </div>
            <div class="bg-green-50 p-4 rounded-lg text-center">
                <div class="text-2xl font-bold text-green-600">${data.files_copied}</div>
                <div class="text-sm text-green-800">Files Organized</div>
            </div>
            <div class="bg-purple-50 p-4 rounded-lg text-center">
                <div class="text-2xl font-bold text-purple-600">${data.total_size}</div>
                <div class="text-sm text-purple-800">Total Size</div>
            </div>
        </div>
        ${data.empty_folders && data.empty_folders.length > 0 ? 
            `<div class="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded">
                <h4 class="font-semibold text-yellow-800 mb-2">Empty Folders:</h4>
                <ul class="text-sm text-yellow-700">
                    ${data.empty_folders.map(folder => `<li>${folder}</li>`).join('')}
                </ul>
            </div>` : ''}
    `;
}

function generateClientSummaryHTML(clientSummary) {
    return clientSummary.map(client => `
        <div class="p-4 border rounded-lg ${client.is_empty ? 'bg-red-50 border-red-200' : 'bg-green-50 border-green-200'}">
            <div class="flex justify-between items-start mb-2">
                <div>
                    <h4 class="font-semibold ${client.is_empty ? 'text-red-800' : 'text-green-800'}">${client.client_name}</h4>
                    <p class="text-sm ${client.is_empty ? 'text-red-600' : 'text-green-600'}">EC: ${client.ec_number}</p>
                </div>
                <div class="text-right">
                    <div class="text-lg font-bold ${client.is_empty ? 'text-red-600' : 'text-green-600'}">${client.total_files}</div>
                    <div class="text-xs ${client.is_empty ? 'text-red-500' : 'text-green-500'}">Files</div>
                </div>
            </div>
            ${client.documents && client.documents.length > 0 ? 
                `<div class="text-xs ${client.is_empty ? 'text-red-600' : 'text-green-600'} mt-2">
                    Documents: ${client.documents.slice(0, 3).join(', ')}${client.documents.length > 3 ? '...' : ''}
                </div>` : ''}
        </div>
    `).join('');
}
