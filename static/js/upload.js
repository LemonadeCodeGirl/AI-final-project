// Drag and Drop Upload Functionality
document.addEventListener("DOMContentLoaded", function () {
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("file-input");
  const browseBtn = document.getElementById("browse-btn");
  const previewArea = document.getElementById("preview-area");
  const previewImage = document.getElementById("preview-image");
  const fileInfo = document.getElementById("file-info");
  const removeBtn = document.getElementById("remove-file");
  const processBtn = document.getElementById("process-button");
  const materialQueryInput = document.getElementById("material-name");
  const sendBtn = document.getElementById("send-button");
  const conversationTextInput = document.getElementById("conversation-text");
  const conversationsContainer = document.getElementById("conversations");
  let selectedFile = null;

  // Helper function to escape HTML
  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  // Helper function to render markdown
  function renderMarkdown(text) {
    if (!text) return "";
    // Convert markdown to HTML
    let html = escapeHtml(text);
    // Split into lines for processing
    const lines = html.split("\n");
    const processedLines = [];
    let inList = false;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      // Check for bullet points (- or * at start of line)
      const bulletMatch = line.match(/^[\s]*[-*]\s+(.+)$/);
      // Check for numbered lists
      const numberMatch = line.match(/^[\s]*\d+\.\s+(.+)$/);

      if (bulletMatch || numberMatch) {
        if (!inList) {
          processedLines.push("<ul>");
          inList = true;
        }
        const content = bulletMatch ? bulletMatch[1] : numberMatch[1];
        processedLines.push(`<li>${content}</li>`);
      } else {
        if (inList) {
          processedLines.push("</ul>");
          inList = false;
        }
        processedLines.push(line);
      }
    }

    if (inList) {
      processedLines.push("</ul>");
    }

    html = processedLines.join("\n");
    // Convert **bold** to <strong>bold</strong>
    html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    // Convert line breaks
    html = html.replace(/\n/g, "<br>");
    return html;
  }

  // Prevent default drag behaviors - optimized with passive listeners where possible
  ["dragenter", "dragover", "dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, preventDefaults, false);
    // Only prevent defaults on body for drop events to avoid blocking page interactions
    if (eventName === "drop") {
      document.body.addEventListener(eventName, preventDefaults, false);
    }
  });

  // Highlight drop zone when item is dragged over it
  ["dragenter", "dragover"].forEach((eventName) => {
    dropZone.addEventListener(eventName, highlight, false);
  });

  ["dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, unhighlight, false);
  });

  // Handle dropped files
  dropZone.addEventListener("drop", handleDrop, false);

  // Handle file input change - optimized
  fileInput.addEventListener("change", handleFileSelect, { passive: true });

  // Handle browse button click - optimized for responsiveness
  browseBtn.addEventListener(
    "click",
    (e) => {
      e.preventDefault();
      e.stopPropagation();
      // Small delay to ensure UI is responsive
      setTimeout(() => {
        fileInput.click();
      }, 10);
    },
    { passive: true }
  );

  // Handle remove file button
  removeBtn.addEventListener("click", removeFile);

  // Handle process button
  processBtn.addEventListener("click", processFile);

  // Handle send button (for text-only conversation)
  if (sendBtn) {
    sendBtn.addEventListener("click", sendConversation);
  }

  // Handle material name input
  materialQueryInput.addEventListener("input", updateProcessButton);

  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  function highlight(e) {
    dropZone.classList.add("drag-over");
  }

  function unhighlight(e) {
    dropZone.classList.remove("drag-over");
  }

  function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    handleFiles(files);
  }

  function handleFileSelect(e) {
    const files = e.target.files;
    handleFiles(files);
  }

  function handleFiles(files) {
    if (files.length > 0) {
      const file = files[0];

      // Validate file type
      if (!file.type.startsWith("image/")) {
        alert("Please select an image file.");
        return;
      }

      // Validate file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        alert("File size must be less than 10MB.");
        return;
      }

      selectedFile = file;
      displayPreview(file);
      updateProcessButton();
    }
  }

  function displayPreview(file) {
    const reader = new FileReader();

    reader.onload = function (e) {
      previewImage.src = e.target.result;
      fileInfo.textContent = `File: ${file.name} (${formatFileSize(
        file.size
      )})`;
      previewArea.style.display = "block";

      // Scroll to preview area
      previewArea.scrollIntoView({ behavior: "smooth" });
    };

    reader.readAsDataURL(file);
  }

  function removeFile() {
    selectedFile = null;
    fileInput.value = "";
    previewArea.style.display = "none";
    previewImage.src = "";
    fileInfo.textContent = "";
    updateProcessButton();
  }

  function updateProcessButton() {
    const hasFile = selectedFile !== null;
    const hasmaterialQuery = materialQueryInput.value.trim() !== "";

    processBtn.disabled = !(hasFile && hasmaterialQuery);
  }

  function sendConversation(e) {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }

    if (!conversationTextInput) {
      console.error("Conversation text input not found");
      return;
    }

    const message = conversationTextInput.value.trim();
    if (!message) {
      alert("Please enter a message before sending.");
      return;
    }

    // Optionally disable the button while sending
    const originalText = sendBtn ? sendBtn.textContent : null;
    if (sendBtn) {
      sendBtn.disabled = true;
      sendBtn.textContent = "Sending...";
    }

    fetch("/api/conversation", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message }),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Server error: ${response.status}`);
        }
        return response.json();
      })
      .then((data) => {
        // Append to conversations area with chat styling
        if (conversationsContainer) {
          // Create user message
          const userMessage = document.createElement("div");
          userMessage.className = "message user-message";
          userMessage.innerHTML = `
            <div class="message-content">
              <div class="message-text">${escapeHtml(message)}</div>
            </div>
          `;
          conversationsContainer.append(userMessage);

          // Create AI message
          const aiMessage = document.createElement("div");
          aiMessage.className = "message ai-message";
          aiMessage.innerHTML = `
            <div class="message-content">
              <div class="message-text">${renderMarkdown(data.message)}</div>
            </div>
          `;
          conversationsContainer.append(aiMessage);
        }

        // Remove alert - messages now appear in chat

        // Clear input
        conversationTextInput.value = "";
      })
      .catch((err) => {
        console.error("Error sending conversation:", err);
        alert("Error sending conversation. Please try again.");
      })
      .finally(() => {
        if (sendBtn) {
          sendBtn.disabled = false;
          sendBtn.textContent = originalText || "Send";
        }
      });
  }

  function processFile() {
    if (!selectedFile) {
      alert("Please select a file first.");
      return;
    }

    const materialQuery = materialQueryInput.value.trim();
    if (!materialQuery) {
      alert("Please enter a material name.");
      return;
    }

    // Show loading state
    const originalText = processBtn.textContent;
    processBtn.disabled = true;
    processBtn.textContent = "Processing...";
    processBtn.style.cursor = "wait";

    // Create FormData for file upload
    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("material_name", materialQuery);

    // Send to backend with timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000); // 60 second timeout

    fetch("/api/upload", {
      method: "POST",
      body: formData,
      signal: controller.signal,
    })
      .then((response) => {
        clearTimeout(timeoutId);
        if (!response.ok) {
          return response.json().then((err) => {
            throw new Error(err.error || `Server error: ${response.status}`);
          });
        }
        return response.json();
      })
      .then((data) => {
        // Add messages to chat interface
        if (conversationsContainer && data.chat_response) {
          // Create user message (with image info)
          const userMessage = document.createElement("div");
          userMessage.className = "message user-message";
          const userText = data.material_name || "What is this?";
          userMessage.innerHTML = `
            <div class="message-content">
              <div class="message-text">${escapeHtml(userText)}</div>
            </div>
          `;
          conversationsContainer.append(userMessage);

          // Create AI message
          const aiMessage = document.createElement("div");
          aiMessage.className = "message ai-message";
          aiMessage.innerHTML = `
            <div class="message-content">
              <div class="message-text">${renderMarkdown(
                data.chat_response
              )}</div>
            </div>
          `;
          conversationsContainer.append(aiMessage);
        }

        // Reset form
        removeFile();
        materialQueryInput.value = "";
      })
      .catch((error) => {
        clearTimeout(timeoutId);
        console.error("Error:", error);
        const errorMsg =
          error.name === "AbortError"
            ? "Upload timed out. Please try again with a smaller file."
            : error.message || "Error uploading file. Please try again.";
        alert(errorMsg);
      })
      .finally(() => {
        // Reset button
        processBtn.disabled = false;
        processBtn.textContent = originalText;
        processBtn.style.cursor = "pointer";
      });
  }

  function formatFileSize(bytes) {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  }

  // Handle camera capture (if supported)
  const takePhotoBtn = document.getElementById("take-photo-button");
  if (takePhotoBtn) {
    takePhotoBtn.addEventListener("click", function () {
      // Create a hidden file input for camera
      const cameraInput = document.createElement("input");
      cameraInput.type = "file";
      cameraInput.accept = "image/*";
      cameraInput.capture = "environment"; // Use back camera on mobile

      cameraInput.addEventListener("change", function (e) {
        if (e.target.files.length > 0) {
          handleFiles(e.target.files);
        }
      });

      cameraInput.click();
    });
  }
});
