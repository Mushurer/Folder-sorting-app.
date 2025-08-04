// Loan Calculator JavaScript Functions

let currentCalculationData = null;

// Set today's date as default
document.addEventListener('DOMContentLoaded', function() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('start-date').value = today;
});

function calculateLoan() {
    const clientName = document.getElementById('client-name').value.trim();
    const initialBalance = parseFloat(document.getElementById('initial-balance').value) || 0;
    const interestRate = parseFloat(document.getElementById('interest-rate').value) || 0;
    const serviceFee = parseFloat(document.getElementById('service-fee').value) || 0;
    const startDate = document.getElementById('start-date').value;

    if (!clientName) {
        alert('Please enter a client name.');
        return;
    }

    if (initialBalance <= 0) {
        alert('Please enter a valid initial balance.');
        return;
    }

    if (!startDate) {
        alert('Please select a start date.');
        return;
    }

    const data = {
        client_name: clientName,
        initial_balance: initialBalance,
        interest_rate: interestRate,
        service_fee: serviceFee,
        start_date: startDate,
        repayments: {}
    };

    fetch('/calculate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.error) {
            alert('Error: ' + result.error);
            return;
        }

        currentCalculationData = result;
        displayScheduleTable(result);
        document.getElementById('results-section').style.display = 'block';
        
        // Scroll to results
        document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while calculating the loan schedule.');
    });
}

function displayScheduleTable(data) {
    const container = document.getElementById('schedule-table-container');
    
    let tableHTML = `
        <div class="overflow-x-auto">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Month End</th>
                        <th>Opening Balance</th>
                        <th>Interest</th>
                        <th>Service Fee</th>
                        <th>Repayment</th>
                        <th>Closing Balance</th>
                    </tr>
                </thead>
                <tbody>
    `;

    data.monthly_data.forEach((month, index) => {
        const monthKey = new Date(month.end_date).toISOString().slice(0, 7); // YYYY-MM format
        tableHTML += `
            <tr>
                <td>${month.end_date}</td>
                <td>R ${month.opening_balance.toFixed(2)}</td>
                <td>R ${month.interest.toFixed(2)}</td>
                <td>R ${month.service_fee.toFixed(2)}</td>
                <td>
                    <input type="number" 
                           class="repayment-input" 
                           value="${month.repayment.toFixed(2)}" 
                           data-month="${monthKey}"
                           step="0.01"
                           min="0">
                </td>
                <td class="${month.closing_balance < 0 ? 'text-green-600' : 'text-blue-600'}">
                    R ${month.closing_balance.toFixed(2)}
                </td>
            </tr>
        `;
    });

    tableHTML += `
                </tbody>
            </table>
        </div>
    `;

    container.innerHTML = tableHTML;
}

function recalculateWithRepayments() {
    if (!currentCalculationData) {
        alert('Please calculate the initial loan schedule first.');
        return;
    }

    // Collect all repayment values from the inputs
    const repayments = {};
    document.querySelectorAll('.repayment-input').forEach(input => {
        const month = input.getAttribute('data-month');
        const value = parseFloat(input.value) || 0;
        repayments[month] = value;
    });

    const data = {
        client_name: document.getElementById('client-name').value.trim(),
        initial_balance: parseFloat(document.getElementById('initial-balance').value) || 0,
        interest_rate: parseFloat(document.getElementById('interest-rate').value) || 0,
        service_fee: parseFloat(document.getElementById('service-fee').value) || 0,
        start_date: document.getElementById('start-date').value,
        repayments: repayments
    };

    fetch('/calculate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.error) {
            alert('Error: ' + result.error);
            return;
        }

        currentCalculationData = result;
        displayScheduleTable(result);
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while recalculating the loan schedule.');
    });
}

function downloadExcel() {
    if (!currentCalculationData) {
        alert('Please calculate the loan schedule first.');
        return;
    }

    const data = {
        ...currentCalculationData,
        download: true
    };

    fetch('/calculate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.blob();
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${currentCalculationData.client_name}_loan_schedule.xlsx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while downloading the Excel file.');
    });
}

function loadClientHistory() {
    const clientName = document.getElementById('client-name').value.trim();
    
    if (!clientName) {
        alert('Please enter a client name first.');
        return;
    }

    fetch(`/get-history/${encodeURIComponent(clientName)}`)
    .then(response => response.json())
    .then(data => {
        if (Object.keys(data).length === 0) {
            alert('No history found for this client.');
            return;
        }

        // Populate form with historical data
        document.getElementById('initial-balance').value = data.initial_balance || '';
        document.getElementById('interest-rate').value = data.interest_rate || '';
        document.getElementById('service-fee').value = data.service_fee || '';
        document.getElementById('start-date').value = data.start_date || '';

        alert('Client history loaded successfully!');
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while loading client history.');
    });
}

function clearForm() {
    document.getElementById('client-name').value = '';
    document.getElementById('initial-balance').value = '';
    document.getElementById('interest-rate').value = '';
    document.getElementById('service-fee').value = '';
    document.getElementById('start-date').value = new Date().toISOString().split('T')[0];
    
    document.getElementById('results-section').style.display = 'none';
    currentCalculationData = null;
}
