
const imageInput = document.getElementById('image-content');
const imagePreview = document.getElementById('image-preview');

const lightbox = document.getElementById('image-lightbox');
const lightboxImage = document.getElementById('lightbox-image');
const closeLightbox = document.getElementById('close-lightbox');
const imageLimitError = document.getElementById('image-limit-error');

// Stores all selected images, even across multiple selections.
let selectedFiles = [];
const MAX_LETTER_IMAGES = 4;

function syncFileInput() {
    const dataTransfer = new DataTransfer();

    selectedFiles.forEach(file => {
        dataTransfer.items.add(file);
    });

    // Make sure all selected images are included when submitting.
    imageInput.files = dataTransfer.files;
}


function renderPreviews() {
    imagePreview.innerHTML = '';

    selectedFiles.forEach((file, index) => {
        const previewItem = document.createElement('div');
        previewItem.classList.add('image-preview-item');

        const img = document.createElement('img');
        const imageURL = URL.createObjectURL(file);

        img.src = imageURL;
        img.alt = file.name;

        // Keep the image URL available for the lightbox.
        img.dataset.fullImage = imageURL;

        const removeButton = document.createElement('button');
        removeButton.type = 'button';
        removeButton.classList.add('remove-image');
        removeButton.textContent = '×';
        removeButton.setAttribute('aria-label', `Remove ${file.name}`);

        removeButton.addEventListener('click', function () {
            URL.revokeObjectURL(imageURL);

            selectedFiles.splice(index, 1);

            if (selectedFiles.length < MAX_LETTER_IMAGES) {
                imageLimitError.textContent = '';
            }

            syncFileInput();
            renderPreviews();
        });

        previewItem.appendChild(img);
        previewItem.appendChild(removeButton);
        imagePreview.appendChild(previewItem);
    });
}

imageInput.addEventListener('change', function () {
    const newFiles = Array.from(this.files);
    let exceededLimit = false;

    newFiles.forEach(file => {
        if (!file.type.startsWith('image/')) return;

        // Prevent accidentally adding the same file twice.
        const alreadySelected = selectedFiles.some(existingFile =>
            existingFile.name === file.name &&
            existingFile.size === file.size &&
            existingFile.lastModified === file.lastModified
        );

        if (!alreadySelected && selectedFiles.length < MAX_LETTER_IMAGES) {
            selectedFiles.push(file);
        } else if (!alreadySelected) {
            exceededLimit = true;
        }
    });

    if (exceededLimit) {
        imageLimitError.textContent = `You can attach up to ${MAX_LETTER_IMAGES} images only.`;
    } else {
        imageLimitError.textContent = '';
    }

    syncFileInput();
    renderPreviews();
});

// Lightbox
imagePreview.addEventListener('click', function (event) {
    const clickedImage = event.target.closest('img');

    if (!clickedImage) return;

    lightboxImage.src = clickedImage.dataset.fullImage;
    lightbox.classList.add('active');
});

// Close using the X button
closeLightbox.addEventListener('click', function () {
    lightbox.classList.remove('active');
    lightboxImage.src = '';
});

// Close by clicking outside the expanded image
lightbox.addEventListener('click', function (event) {
    if (event.target === lightbox) {
        lightbox.classList.remove('active');
        lightboxImage.src = '';
    }
});

// Close using the Escape key
document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && lightbox.classList.contains('active')) {
        lightbox.classList.remove('active');
        lightboxImage.src = '';
    }
});