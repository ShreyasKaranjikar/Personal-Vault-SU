let entries = [];
let current = null;
let isSubmitting = false;

// Modal elements
const modal = document.getElementById('entryModal');
const generatorModal = document.getElementById('generatorModal');
const deleteConfirmModal = document.getElementById('deleteConfirmModal');
const addNewBtn = document.getElementById('addNewBtn');
const editEntryBtn = document.getElementById('editEntryBtn');
const deleteEntryBtn = document.getElementById('deleteEntryBtn');
const closeBtn = document.querySelector('.close');
const closeGeneratorBtn = document.querySelector('.close-generator');
const closeConfirmBtn = document.querySelector('.close-confirm');
const cancelBtn = document.getElementById('cancelBtn');
const cancelDeleteBtn = document.getElementById('cancelDelete');
const confirmDeleteBtn = document.getElementById('confirmDelete');
const entryForm = document.getElementById('entryForm');
const generatePasswordBtn = document.getElementById('generatePasswordBtn');
const usePasswordBtn = document.getElementById('usePasswordBtn');
const regenerateBtn = document.getElementById('regenerateBtn');
const deleteItemName = document.getElementById('deleteItemName');

// ========== UTILITY FUNCTIONS ==========
function compareIds(id1, id2) {
    return String(id1) === String(id2);
}

// Add this function to show relative time instead of focusing on IDs
function formatDate(dateString) {
    if (!dateString) return '';

    try {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / (1000 * 60));
        const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
        const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins} minute${diffMins > 1 ? 's' : ''} ago`;
        if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
        if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;

        // For older entries, show actual date
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
            hour12: false
        });
    } catch (e) {
        return dateString;
    }
}

// ========== EVENT LISTENERS ==========
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    console.log('Initializing app...');

    // Initialize buttons with smooth transitions
    const actionButtons = [editEntryBtn, deleteEntryBtn];
    actionButtons.forEach(btn => {
        if (btn) {
            btn.classList.add('hidden');
            btn.style.display = 'block'; // Ensure buttons are in DOM flow
        }
    });

    // Show only Add New button initially with smooth transition
    if (addNewBtn) {
        setTimeout(() => {
            addNewBtn.classList.remove('hidden');
        }, 100);
    }

    // Main action buttons
    if (addNewBtn) addNewBtn.addEventListener('click', () => openModal());
    if (editEntryBtn) editEntryBtn.addEventListener('click', () => openModal(true));
    if (deleteEntryBtn) deleteEntryBtn.addEventListener('click', openDeleteConfirm);

    // Close buttons
    if (closeBtn) closeBtn.addEventListener('click', () => closeModal());
    if (closeGeneratorBtn) closeGeneratorBtn.addEventListener('click', () => closeGenerator());
    if (closeConfirmBtn) closeConfirmBtn.addEventListener('click', closeDeleteConfirm);

    // Cancel buttons
    if (cancelBtn) cancelBtn.addEventListener('click', () => closeModal());
    if (cancelDeleteBtn) cancelDeleteBtn.addEventListener('click', closeDeleteConfirm);
    if (confirmDeleteBtn) confirmDeleteBtn.addEventListener('click', confirmDelete);

    // Form submission
    if (entryForm) {
        entryForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveEntry();
        });
    }

    // Save button click handler
    const saveBtn = document.getElementById('saveBtn');
    if (saveBtn) {
        saveBtn.addEventListener('click', function(e) {
            e.preventDefault();
            saveEntry();
        });
    }

    // Password visibility toggle for input field
    const toggleInputPassword = document.getElementById('toggleInputPassword');
    if (toggleInputPassword) {
        toggleInputPassword.addEventListener('click', function() {
            const passwordInput = document.getElementById('inputPassword');
            if (!passwordInput) return;

            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                this.innerHTML = '🙈';
                this.title = 'Hide password';
            } else {
                passwordInput.type = 'password';
                this.innerHTML = '👁️';
                this.title = 'Show password';
            }
        });
    }

    // ===== PASSWORD GENERATOR BUTTONS =====
    if (generatePasswordBtn) {
        generatePasswordBtn.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('Generate password button clicked');
            openGenerator();
        });
    }

    if (usePasswordBtn) {
        usePasswordBtn.addEventListener('click', function(e) {
            e.preventDefault();
            useGeneratedPassword();
        });
    }

    if (regenerateBtn) {
        regenerateBtn.addEventListener('click', function(e) {
            e.preventDefault();
            generatePassword();
        });
    }

    // Tab switching for generator
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const tab = this.dataset.tab;
            switchGeneratorTab(tab);
        });
    });

    // Range displays for generator
    const passwordLength = document.getElementById('passwordLength');
    if (passwordLength) {
        passwordLength.addEventListener('input', function() {
            const lengthValue = document.getElementById('lengthValue');
            if (lengthValue) lengthValue.textContent = this.value;
        });
    }

    const wordCount = document.getElementById('wordCount');
    if (wordCount) {
        wordCount.addEventListener('input', function() {
            const wordCountValue = document.getElementById('wordCountValue');
            if (wordCountValue) wordCountValue.textContent = this.value;
        });
    }

    // Copy buttons for generated passwords
    const copyGenerated = document.getElementById('copyGenerated');
    if (copyGenerated) {
        copyGenerated.addEventListener('click', function() {
            const generatedPassword = document.getElementById('generatedPassword');
            if (generatedPassword) copyToClipboard(generatedPassword.value, 'Password');
        });
    }

    const copyPassphrase = document.getElementById('copyPassphrase');
    if (copyPassphrase) {
        copyPassphrase.addEventListener('click', function() {
            const generatedPassphrase = document.getElementById('generatedPassphrase');
            if (generatedPassphrase) copyToClipboard(generatedPassphrase.value, 'Passphrase');
        });
    }

    // Close modals when clicking outside
    document.addEventListener('click', function(e) {
        const entryModal = document.getElementById('entryModal');
        const generatorModal = document.getElementById('generatorModal');
        const deleteModal = document.getElementById('deleteConfirmModal');

        if (entryModal && entryModal.style.display === 'flex' && e.target === entryModal) {
            closeModal();
        }

        if (generatorModal && generatorModal.style.display === 'flex' && e.target === generatorModal) {
            closeGenerator();
        }

        if (deleteModal && deleteModal.style.display === 'flex' && e.target === deleteModal) {
            closeDeleteConfirm();
        }
    });

    // Close modals with Escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            if (modal && modal.style.display === 'flex') closeModal();
            if (generatorModal && generatorModal.style.display === 'flex') closeGenerator();
            if (deleteConfirmModal && deleteConfirmModal.style.display === 'flex') closeDeleteConfirm();
        }
    });

    // UI Interactions
    const toggleView = document.getElementById('toggleView');
    if (toggleView) {
        toggleView.addEventListener('click', function() {
            togglePasswordVisibility();
        });
    }

    const copyUser = document.getElementById('copyUser');
    if (copyUser) {
        copyUser.addEventListener('click', function() {
            copyUsername();
        });
    }

    const copyPass = document.getElementById('copyPass');
    if (copyPass) {
        copyPass.addEventListener('click', function() {
            copyPassword();
        });
    }

    const openSite = document.getElementById('openSite');
    if (openSite) {
        openSite.addEventListener('click', function() {
            openWebsite();
        });
    }

    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            handleSearch(e);
        });
    }

    // Health check button
    const healthCheckBtn = document.getElementById('healthCheckBtn');
        if (healthCheckBtn) {
            healthCheckBtn.addEventListener('click', () => {
            window.location.href = '/db_health';
            });
        }

    // Initial data load
    fetchEntries();
}

// ========== DATA MANAGEMENT ==========
async function fetchEntries() {
    try {
        const res = await fetch('/api/list');
        const data = await res.json();

        if (data.error) {
            console.error('Error fetching entries:', data.error);
            showNotification('Error loading entries', 'error');
            return [];
        }

        // Store the current entry ID and password before updating
        const currentEntryId = current ? current.id : null;
        const currentPassword = current ? current.password : null;

        // Update entries array
        entries = data.entries || [];

        // If we had a current entry selected, update the current object with fresh data
        if (currentEntryId) {
            const freshEntry = entries.find(entry => compareIds(entry.id, currentEntryId));
            if (freshEntry) {
                // Preserve the password if we're editing the current entry
                if (currentPassword && compareIds(currentEntryId, freshEntry.id)) {
                    freshEntry.password = currentPassword;
                }
                current = freshEntry;
            }
        }

        renderList(entries);

        // Return the entries for promise chaining
        return entries;
    } catch (error) {
        console.error('Network error:', error);
        showNotification('Network error loading entries', 'error');
        return [];
    }
}

function renderList(list) {
    const ul = document.getElementById('entriesList');
    if (!ul) return;

    // Store which entry was active before re-render
    const previouslyActiveId = current ? current.id : null;

    ul.innerHTML = '';

    if (list.length === 0) {
        ul.innerHTML = `
            <div class="text-center text-muted" style="padding: 40px 20px;">
                <div style="font-size: 48px; margin-bottom: 16px;">🔒</div>
                <div>No entries found</div>
                <div style="font-size: 12px; margin-top: 8px;">Click "Add New" to create your first entry</div>
            </div>
        `;
        return;
    }

    list.forEach(item => {
        const li = document.createElement('li');
        li.className = 'entry';
        li.dataset.id = item.id;

        // If this was the previously active entry, keep it active
        if (compareIds(previouslyActiveId, item.id)) {
            li.classList.add('active');
        }

        const firstLetter = (item.app_name || '?').charAt(0).toUpperCase();
        const username = item.username || item.email || 'No username';

        li.innerHTML = `
            <div class="app-icon">${firstLetter}</div>
            <div class="entry-content">
                <div class="entry-title">${item.app_name || 'Unnamed'}</div>
                <div class="entry-meta">${username}</div>
            </div>
        `;

        li.addEventListener('click', () => selectEntry(item.id, li));
        ul.appendChild(li);
    });
}

async function selectEntry(id, liElem) {
    // Remove active class from all entries
    document.querySelectorAll('.entry').forEach(e => e.classList.remove('active'));

    // Add active class to clicked entry
    liElem.classList.add('active');

    // Disable all action buttons during loading
    disableAllActions();

    // Show loading state
    const appTitle = document.getElementById('appTitle');
    const username = document.getElementById('username');
    const password = document.getElementById('password');
    const website = document.getElementById('website');
    const itemHistory = document.getElementById('itemHistory');
    const itemFolder = document.getElementById('itemFolder');

    if (appTitle) appTitle.innerText = 'Loading...';
    if (username) username.innerText = '—';
    if (password) {
        password.innerText = '••••••••••••';
        password.classList.add('masked');
    }
    if (website) website.innerText = '—';
    if (itemHistory) itemHistory.innerText = '—';
    if (itemFolder) itemFolder.innerText = '—';

    // Reset password visibility in display
    const toggleBtn = document.getElementById('toggleView');
    if (toggleBtn) {
        toggleBtn.innerHTML = '👁️';
        toggleBtn.title = 'Show password';
    }

    try {
        const res = await fetch(`/api/get/${id}`);
        const data = await res.json();

        if (data.error) {
            if (appTitle) appTitle.innerText = 'Error';
            if (username) username.innerText = data.error;
            showNotification('Error loading entry', 'error');
            return;
        }

        const entry = data.entry;
        current = entry;

        // Update UI with entry data using centralized function
        updateEntryDisplay(entry);

        // Show edit and delete buttons when data is loaded
        showActionButtons();

        // Enable all action buttons when data is loaded
        enableAllActions();

    } catch (error) {
        console.error('Error selecting entry:', error);
        if (appTitle) appTitle.innerText = 'Error';
        if (username) username.innerText = 'Failed to load entry';
        showNotification('Error loading entry details', 'error');
    }
}

// ========== CLEAR SELECTION FUNCTION ==========
function clearSelection() {
    // Clear current selection
    current = null;

    // Remove active class from all entries
    document.querySelectorAll('.entry').forEach(e => e.classList.remove('active'));

    // Reset display fields to default state
    const appTitle = document.getElementById('appTitle');
    const username = document.getElementById('username');
    const password = document.getElementById('password');
    const website = document.getElementById('website');
    const itemHistory = document.getElementById('itemHistory');
    const itemFolder = document.getElementById('itemFolder');

    if (appTitle) appTitle.innerText = 'Select an entry';
    if (username) username.innerText = '—';
    if (password) {
        password.innerText = '••••••••••••';
        password.classList.add('masked');
        delete password.dataset.real;
    }
    if (website) website.innerText = '—';
    if (itemHistory) itemHistory.innerText = '—';
    if (itemFolder) itemFolder.innerText = '—';

    // Reset password visibility toggle
    const toggleBtn = document.getElementById('toggleView');
    if (toggleBtn) {
        toggleBtn.innerHTML = '👁️';
        toggleBtn.title = 'Show password';
    }

    // Smoothly hide action buttons
    hideActionButtons();

    // Disable action buttons
    disableAllActions();
}

// ========== BUTTON VISIBILITY FUNCTIONS ==========
function showActionButtons() {
    setTimeout(() => {
        if (editEntryBtn) editEntryBtn.classList.remove('hidden');
        if (deleteEntryBtn) deleteEntryBtn.classList.remove('hidden');
    }, 150);
}

function hideActionButtons() {
    setTimeout(() => {
        if (editEntryBtn) editEntryBtn.classList.add('hidden');
        if (deleteEntryBtn) deleteEntryBtn.classList.add('hidden');
    }, 150);
}

// Helper functions for button states
function disableAllActions() {
    const actionButtons = [
        document.getElementById('editEntryBtn'),
        document.getElementById('deleteEntryBtn'),
        document.getElementById('copyUser'),
        document.getElementById('toggleView'),
        document.getElementById('copyPass'),
        document.getElementById('openSite')
    ];

    actionButtons.forEach(btn => {
        if (btn) btn.disabled = true;
    });
}

function enableAllActions() {
    const actionButtons = [
        document.getElementById('editEntryBtn'),
        document.getElementById('deleteEntryBtn'),
        document.getElementById('copyUser'),
        document.getElementById('toggleView'),
        document.getElementById('copyPass'),
        document.getElementById('openSite')
    ];

    actionButtons.forEach(btn => {
        if (btn) btn.disabled = false;
    });
}

// ========== DELETE FUNCTIONALITY ==========
function openDeleteConfirm() {
    if (!current) return;

    // Set the item name in confirmation message
    if (deleteItemName) {
        deleteItemName.textContent = current.app_name || 'Unnamed Entry';
    }

    // Show confirmation modal
    deleteConfirmModal.style.display = 'flex';
    setTimeout(() => {
        deleteConfirmModal.classList.add('active');
    }, 10);
}

function closeDeleteConfirm() {
    deleteConfirmModal.classList.remove('active');
    setTimeout(() => {
        deleteConfirmModal.style.display = 'none';
        // Reset delete button state
        if (confirmDeleteBtn) {
            confirmDeleteBtn.textContent = 'Delete Permanently';
            confirmDeleteBtn.disabled = false;
        }
    }, 300);
}

async function confirmDelete() {
    if (!current) return;

    try {
        // Show loading state
        confirmDeleteBtn.textContent = 'Deleting...';
        confirmDeleteBtn.disabled = true;

        const response = await fetch(`/api/delete/${current.id}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (result.success) {
            showNotification('Entry deleted successfully', 'success');
            closeDeleteConfirm();

            // Use clearSelection function instead of duplicated code
            clearSelection();

            // Refresh the entries list
            fetchEntries();
        } else {
            showNotification('Error deleting entry: ' + result.error, 'error');
            // Restore button state on error
            confirmDeleteBtn.textContent = 'Delete Permanently';
            confirmDeleteBtn.disabled = false;
        }
    } catch (error) {
        console.error('Delete error:', error);
        showNotification('Error deleting entry: ' + error.message, 'error');

        // Restore button state on error
        confirmDeleteBtn.textContent = 'Delete Permanently';
        confirmDeleteBtn.disabled = false;
    }
}

// ========== MODAL MANAGEMENT ==========
function openModal(isEdit = false) {
    if (!modal) return;

    const modalTitle = document.getElementById('modalTitle');
    const entryId = document.getElementById('entryId');

    if (!modalTitle || !entryId) return;

    // Reset input password visibility
    const passwordInput = document.getElementById('inputPassword');
    const inputToggleBtn = document.getElementById('toggleInputPassword');

    if (passwordInput) {
        passwordInput.type = 'password';
    }
    if (inputToggleBtn) {
        inputToggleBtn.innerHTML = '👁️';
        inputToggleBtn.title = 'Show password';
    }

    if (isEdit && current) {
        // Edit mode - populate form with current data
        modalTitle.textContent = 'Edit Entry';
        entryId.value = current.id;
        document.getElementById('inputAppName').value = current.app_name || '';
        document.getElementById('inputFolder').value = current.category || '';
        document.getElementById('inputUsername').value = current.username || current.email || '';
        document.getElementById('inputPassword').value = current.password || '';
        document.getElementById('inputWebsite').value = current.website || current.url || '';
        document.getElementById('inputNotes').value = current.notes || '';
    } else {
        // Create mode - clear form
        modalTitle.textContent = 'Add New Entry';
        entryId.value = '';
        if (entryForm) entryForm.reset();
    }

    // Show modal with animation
    modal.style.display = 'flex';
    setTimeout(() => {
        modal.classList.add('active');
        // Focus on first input
        const firstInput = document.getElementById('inputAppName');
        if (firstInput) firstInput.focus();
    }, 10);
}

function closeModal(keepSelection = false) {
    if (!modal) return;

    modal.classList.remove('active');

    // Wait for animation to complete before hiding
    setTimeout(() => {
        modal.style.display = 'none';
        if (entryForm) entryForm.reset();

        // If we're keeping selection (after successful edit), don't clear anything
        if (!keepSelection) {
            // Only clear selection if we're not keeping it
            // This prevents the "Select an entry" state after editing
        }
    }, 300);
}

function openGenerator() {
    console.log('Opening password generator...');

    if (!generatorModal) {
        console.error('Generator modal not found!');
        return;
    }

    generatePassword(); // Generate initial password
    generatorModal.style.display = 'flex';

    setTimeout(() => {
        generatorModal.classList.add('active');
    }, 10);
}

function closeGenerator() {
    if (!generatorModal) return;

    generatorModal.classList.remove('active');

    setTimeout(() => {
        generatorModal.style.display = 'none';
    }, 300);
}

function switchGeneratorTab(tab) {
    // Update active tab button
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
    });

    // Update active tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === tab + 'Tab');
    });

    // Generate content for the active tab
    if (tab === 'password') {
        generatePassword();
    } else {
        generatePassphrase();
    }
}

// ========== PASSWORD GENERATOR ==========
function generatePassword() {
    console.log('Generating password...');

    const length = document.getElementById('passwordLength');
    const includeUpper = document.getElementById('includeUpper');
    const includeLower = document.getElementById('includeLower');
    const includeNumbers = document.getElementById('includeNumbers');
    const includeSpecial = document.getElementById('includeSpecial');
    const minNumbers = document.getElementById('minNumbers');
    const minSpecial = document.getElementById('minSpecial');
    const avoidAmbiguous = document.getElementById('avoidAmbiguous');
    const generatedPassword = document.getElementById('generatedPassword');

    if (!length || !includeUpper || !includeLower || !includeNumbers || !includeSpecial ||
        !minNumbers || !minSpecial || !avoidAmbiguous || !generatedPassword) {
        console.error('Missing generator elements');
        return;
    }

    const password = generateStrongPassword({
        length: parseInt(length.value),
        includeUpper: includeUpper.checked,
        includeLower: includeLower.checked,
        includeNumbers: includeNumbers.checked,
        includeSpecial: includeSpecial.checked,
        minNumbers: parseInt(minNumbers.value),
        minSpecial: parseInt(minSpecial.value),
        avoidAmbiguous: avoidAmbiguous.checked
    });

    generatedPassword.value = password;
    console.log('Generated password:', password);
}

function generatePassphrase() {
    console.log('Generating passphrase...');

    const wordCount = document.getElementById('wordCount');
    const wordSeparator = document.getElementById('wordSeparator');
    const capitalizeWords = document.getElementById('capitalizeWords');
    const generatedPassphrase = document.getElementById('generatedPassphrase');

    if (!wordCount || !wordSeparator || !capitalizeWords || !generatedPassphrase) {
        console.error('Missing passphrase elements');
        return;
    }

    const separator = wordSeparator.value || '-';

    const wordList = [
        'apple', 'brave', 'cloud', 'dragon', 'eagle', 'forest', 'garden', 'hidden',
        'island', 'jungle', 'knight', 'lighthouse', 'mountain', 'night', 'ocean',
        'puzzle', 'quiet', 'river', 'sunset', 'tree', 'unity', 'valley', 'water'
    ];

    const specialChars = ['!', '@', '#', '$', '%', '&'];

    let passphrase = [];
    for (let i = 0; i < parseInt(wordCount.value); i++) {
        let word = wordList[Math.floor(Math.random() * wordList.length)];
        if (capitalizeWords.checked) {
            word = word.charAt(0).toUpperCase() + word.slice(1);
        }
        passphrase.push(word);
    }

    // Add a random special character and number
    const finalPassphrase = passphrase.join(separator) +
                           Math.floor(Math.random() * 10) +
                           specialChars[Math.floor(Math.random() * specialChars.length)];

    generatedPassphrase.value = finalPassphrase;
    console.log('Generated passphrase:', finalPassphrase);
}

function generateStrongPassword(options) {
    const {
        length,
        includeUpper,
        includeLower,
        includeNumbers,
        includeSpecial,
        minNumbers,
        minSpecial,
        avoidAmbiguous
    } = options;

    const upper = avoidAmbiguous ? 'ABCDEFGHJKLMNPQRSTUVWXYZ' : 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    const lower = avoidAmbiguous ? 'abcdefghijkmnpqrstuvwxyz' : 'abcdefghijklmnopqrstuvwxyz';
    const numbers = avoidAmbiguous ? '23456789' : '0123456789';
    const special = '!@#$%^&*';

    let allChars = '';
    let password = '';

    if (includeUpper) allChars += upper;
    if (includeLower) allChars += lower;
    if (includeNumbers) allChars += numbers;
    if (includeSpecial) allChars += special;

    // Ensure minimum requirements
    if (includeNumbers && minNumbers > 0) {
        for (let i = 0; i < minNumbers; i++) {
            password += numbers.charAt(Math.floor(Math.random() * numbers.length));
        }
    }

    if (includeSpecial && minSpecial > 0) {
        for (let i = 0; i < minSpecial; i++) {
            password += special.charAt(Math.floor(Math.random() * special.length));
        }
    }

    // Fill remaining length
    while (password.length < length) {
        password += allChars.charAt(Math.floor(Math.random() * allChars.length));
    }

    // Shuffle the password
    return password.split('').sort(() => Math.random() - 0.5).join('');
}

function useGeneratedPassword() {
    const activeTab = document.querySelector('.tab-btn.active');
    const passwordField = document.getElementById('inputPassword');

    if (!activeTab || !passwordField) return;

    if (activeTab.dataset.tab === 'password') {
        const generatedPassword = document.getElementById('generatedPassword');
        if (generatedPassword) passwordField.value = generatedPassword.value;
    } else {
        const generatedPassphrase = document.getElementById('generatedPassphrase');
        if (generatedPassphrase) passwordField.value = generatedPassphrase.value;
    }

    closeGenerator();
    showNotification('Password applied to form', 'success');
}

// ========== ENTRY MANAGEMENT ==========
async function saveEntry() {
    if (isSubmitting) {
        console.log('Save already in progress');
        return;
    }

    isSubmitting = true;

    const entryId = document.getElementById('entryId');
    const inputAppName = document.getElementById('inputAppName');
    const inputFolder = document.getElementById('inputFolder');
    const inputUsername = document.getElementById('inputUsername');
    const inputPassword = document.getElementById('inputPassword');
    const inputWebsite = document.getElementById('inputWebsite');
    const inputNotes = document.getElementById('inputNotes');

    if (!entryId || !inputAppName || !inputPassword) {
        showNotification('Form elements not found', 'error');
        isSubmitting = false;
        return;
    }

    // Get form values
    const formData = {
        app_name: inputAppName.value.trim(),
        category: inputFolder ? inputFolder.value : '',
        username: inputUsername ? inputUsername.value.trim() : '',
        password: inputPassword.value,
        website: inputWebsite ? inputWebsite.value.trim() : '',
        notes: inputNotes ? inputNotes.value.trim() : ''
    };

    console.log('Saving entry data:', formData);

    // Validate required fields
    if (!formData.app_name) {
        showNotification('Item name is required', 'error');
        inputAppName.focus();
        isSubmitting = false;
        return;
    }

    if (!formData.password) {
        showNotification('Password is required', 'error');
        inputPassword.focus();
        isSubmitting = false;
        return;
    }

    const url = entryId.value ? `/api/update/${entryId.value}` : '/api/create';
    const method = entryId.value ? 'PUT' : 'POST';

    try {
        // Show loading state on save button
        const saveBtn = document.getElementById('saveBtn');
        const originalText = saveBtn ? saveBtn.textContent : 'Save';

        if (saveBtn) {
            saveBtn.textContent = 'Saving...';
            saveBtn.disabled = true;
        }

        console.log('Making API call:', { url, method, formData });

        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });

        const result = await response.json();
        console.log('API response:', result);

        // Restore button state
        if (saveBtn) {
            saveBtn.textContent = originalText;
            saveBtn.disabled = false;
        }

        if (result.success) {
            showNotification(entryId.value ? 'Entry updated successfully' : 'Entry created successfully', 'success');

            if (entryId.value) {
                // EDITING EXISTING ENTRY
                const wasEditingCurrentEntry = current && compareIds(current.id, entryId.value);
                const editedEntryId = entryId.value;

                // Update the current entry immediately with the form data
                if (wasEditingCurrentEntry) {
                    updateCurrentEntry(formData, editedEntryId);
                }

                // Close modal first
                closeModal(true);

                // Refresh the entries list
                await fetchEntries();

                if (wasEditingCurrentEntry) {
                    console.log('Editing currently selected entry, restoring selection and display');

                    // Use locally updated data which contains the password instead of fetching from server
                    console.log('Using locally updated entry data with password');

                    // Force UI update with our current data that has the password
                    updateEntryDisplay(current);

                    // Restore the active visual state after list re-render
                    const updatedEntryElement = document.querySelector(`.entry[data-id="${editedEntryId}"]`);
                    if (updatedEntryElement) {
                        // Remove active class from all entries first
                        document.querySelectorAll('.entry').forEach(e => e.classList.remove('active'));
                        // Add active class to the edited entry
                        updatedEntryElement.classList.add('active');
                        console.log('Selection restored after edit');
                    }
                } else {
                    console.log('Editing different entry, no selection change needed');
                }
            } else {
                // CREATING NEW ENTRY
                closeModal();
                clearSelection();
                await fetchEntries();
            }
        } else {
            showNotification('Error saving entry: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('Save error:', error);
        showNotification('Error saving entry: ' + error.message, 'error');

        // Restore button state on error
        const saveBtn = document.getElementById('saveBtn');
        if (saveBtn) {
            saveBtn.textContent = 'Save';
            saveBtn.disabled = false;
        }
    }

    isSubmitting = false;
}

// ===== FUNCTION: Update current entry data locally =====
function updateCurrentEntry(formData, entryId) {
    if (!current || !compareIds(current.id, entryId)) return;

    console.log('Updating current entry locally:', { ...formData, password: '***' });

    // Update current object with all possible fields
    current.app_name = formData.app_name || current.app_name;
    current.category = formData.category || current.category;
    current.username = formData.username || current.username;
    current.email = formData.username || current.email;
    current.password = formData.password || current.password; // CRITICAL: Preserve the password
    current.website = formData.website || current.website;
    current.url = formData.website || current.url;
    current.notes = formData.notes || current.notes;
    current.updated_at = new Date().toISOString();

    // Also update the entry in the entries array
    const entryIndex = entries.findIndex(entry => compareIds(entry.id, entryId));
    if (entryIndex !== -1) {
        entries[entryIndex] = { ...entries[entryIndex], ...formData };
        entries[entryIndex].updated_at = current.updated_at;
        // Ensure password is preserved in entries array too
        entries[entryIndex].password = formData.password;
    }

    // Update UI immediately with the actual password data
    updateEntryDisplay(current);

    // Also update the entry in the list visually
    updateEntryInList(current);
}

// ===== FUNCTION: Update entry in the list =====
function updateEntryInList(entry) {
    const entryElement = document.querySelector(`.entry[data-id="${entry.id}"]`);
    if (!entryElement) return;

    const firstLetter = (entry.app_name || '?').charAt(0).toUpperCase();
    const username = entry.username || entry.email || 'No username';

    entryElement.innerHTML = `
        <div class="app-icon">${firstLetter}</div>
        <div class="entry-content">
            <div class="entry-title">${entry.app_name || 'Unnamed'}</div>
            <div class="entry-meta">${username}</div>
        </div>
    `;

    // Reattach click event
    entryElement.addEventListener('click', () => selectEntry(entry.id, entryElement));
}

// ===== FUNCTION: Update entry display =====
function updateEntryDisplay(entry) {
    const appTitle = document.getElementById('appTitle');
    const username = document.getElementById('username');
    const password = document.getElementById('password');
    const website = document.getElementById('website');
    const itemFolder = document.getElementById('itemFolder');
    const itemHistory = document.getElementById('itemHistory');

    if (appTitle) appTitle.innerText = entry.app_name || '—';
    if (username) username.innerText = entry.username || entry.email || '—';

    // Robust password handling - ensure real password is always stored
    if (password) {
        if (entry.password) {
            password.dataset.real = entry.password;
        }
        // Always mask password on display update
        password.innerText = '••••••••••••';
        password.classList.add('masked');
    }

    if (website) website.innerText = entry.website || entry.url || '—';
    if (itemFolder) itemFolder.innerText = entry.category || '—';

    // Update history
    let hist = '';
    if (entry.updated_at) hist += `Last edited: ${formatDate(entry.updated_at)}\n`;
    if (entry.created_at) hist += `Created: ${formatDate(entry.created_at)}`;
    if (itemHistory) itemHistory.innerText = hist || '—';

    // Reset password visibility - ensure it's always hidden after update
    const toggleBtn = document.getElementById('toggleView');
    if (toggleBtn) {
        toggleBtn.innerHTML = '👁️';
        toggleBtn.title = 'Show password';
    }

    console.log('Entry display updated with password available:', !!password?.dataset.real);
}

// ========== UI INTERACTIONS ==========
function togglePasswordVisibility() {
    const pwDiv = document.getElementById('password');
    const toggleBtn = document.getElementById('toggleView');

    if (!pwDiv || !toggleBtn) return;

    if (pwDiv.classList.contains('masked')) {
        pwDiv.classList.remove('masked');
        pwDiv.innerText = pwDiv.dataset.real || '—';
        toggleBtn.innerHTML = '🙈';
        toggleBtn.title = 'Hide password';
    } else {
        pwDiv.classList.add('masked');
        pwDiv.innerText = '••••••••••••';
        toggleBtn.innerHTML = '👁️';
        toggleBtn.title = 'Show password';
    }
}

async function copyUsername() {
    const username = document.getElementById('username');
    if (username && username.innerText !== '—') {
        await copyToClipboard(username.innerText, 'Username');
    }
}

async function copyPassword() {
    const password = document.getElementById('password');
    if (password && password.dataset.real) {
        await copyToClipboard(password.dataset.real, 'Password');
    }
}

function openWebsite() {
    const website = document.getElementById('website');
    if (website && website.innerText !== '—') {
        const url = website.innerText;
        const fullUrl = url.startsWith('http') ? url : 'https://' + url;
        window.open(fullUrl, '_blank');
    }
}

function handleSearch(e) {
    const query = e.target.value.toLowerCase().trim();

    if (query === '') {
        renderList(entries);
        return;
    }

    const filtered = entries.filter(entry => {
        const appName = (entry.app_name || '').toLowerCase();
        const username = (entry.username || '').toLowerCase();
        const email = (entry.email || '').toLowerCase();
        const website = (entry.website || '').toLowerCase();

        return appName.includes(query) ||
               username.includes(query) ||
               email.includes(query) ||
               website.includes(query);
    });

    renderList(filtered);
}

// ========== UTILITY FUNCTIONS ==========
async function copyToClipboard(text, type = 'Text') {
    try {
        await navigator.clipboard.writeText(text);
        showNotification(`${type} copied to clipboard`, 'success');
    } catch (err) {
        console.error('Failed to copy:', err);
        showNotification('Failed to copy to clipboard', 'error');
    }
}

function showNotification(message, type = 'info') {
    // Remove existing notification
    const existingNotification = document.querySelector('.notification');
    if (existingNotification) {
        existingNotification.remove();
    }

    // Create new notification
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;

    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 10000;
        transform: translateX(100%);
        transition: transform 0.3s ease;
        max-width: 300px;
        word-wrap: break-word;
    `;

    // Set background color based on type
    const bgColor = type === 'success' ? '#51cf66' :
                   type === 'error' ? '#ff6b6b' :
                   type === 'warning' ? '#fcc419' :
                   '#2d9fff';

    notification.style.backgroundColor = bgColor;

    document.body.appendChild(notification);

    // Animate in
    setTimeout(() => {
        notification.style.transform = 'translateX(0)';
    }, 10);

    // Auto remove after 3 seconds
    setTimeout(() => {
        notification.style.transform = 'translateX(100%)';
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 300);
    }, 3000);
}

async function checkDatabaseHealth() {
    try {
        const response = await fetch('/api/database/health');
        const data = await response.json();

        if (data.health) {
            console.log('Database Health:', data.health);
            // You can display this in a hidden admin panel or log it
            if (data.health.id_efficiency_percent < 25) {
                console.warn('Database ID efficiency is low - consider optimization');
            }
        }
    } catch (error) {
        console.error('Error checking database health:', error);
    }
}

// Add this function for manual optimization
async function optimizeDatabase() {
    try {
        const response = await fetch('/api/database/optimize', {
            method: 'POST'
        });
        const data = await response.json();

        if (data.success) {
            showNotification('Database optimized successfully', 'success');
        } else {
            showNotification('Optimization failed: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('Error optimizing database:', error);
        showNotification('Error optimizing database', 'error');
    }
}
