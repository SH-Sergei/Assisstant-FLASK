document.getElementById('chat-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    const input = document.getElementById('user-input');
    const chatBox = document.getElementById('chat-box');
    const userMessage = input.value.trim();
    if (!userMessage) return;

    // Display user message
    const userDiv = document.createElement('div');
    userDiv.className = 'message user';
    userDiv.innerHTML = `<strong>Вы:</strong> ${userMessage}`;
    chatBox.appendChild(userDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
    input.value = '';

    // Send to backend
    const response = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({message: userMessage})
    });
    const data = await response.json();

    // Format and display LLM response
    const formattedReply = formatLLMResponse(data.reply);
    const llmDiv = document.createElement('div');
    llmDiv.className = 'message llm';
    llmDiv.innerHTML = `<strong>Ассистент:</strong> ${formattedReply}`;
    chatBox.appendChild(llmDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
});

// Function to format LLM response with numbered and unordered lists
function formatLLMResponse(text) {
    const lines = text.split('\n');
    let formattedText = '';
    let inOrderedList = false;
    let inUnorderedList = false;

    lines.forEach(line => {
        const trimmedLine = line.trim();
        // Check for numbered list (e.g., "1.", "2.")
        if (/^\d+\./.test(trimmedLine)) {
            if (inUnorderedList) {
                formattedText += '</ul>';
                inUnorderedList = false;
            }
            if (!inOrderedList) {
                formattedText += '<ol>';
                inOrderedList = true;
            }
            formattedText += `<li>${trimmedLine.replace(/^\d+\.\s*/, '')}</li>`;
        }
        // Check for unordered list (e.g., "- Item", "* Item")
        else if (/^[-*]\s+/.test(trimmedLine)) {
            if (inOrderedList) {
                formattedText += '</ol>';
                inOrderedList = false;
            }
            if (!inUnorderedList) {
                formattedText += '<ul>';
                inUnorderedList = true;
            }
            formattedText += `<li>${trimmedLine.replace(/^[-*]\s+/, '')}</li>`;
        }
        // Regular text
        else {
            if (inOrderedList) {
                formattedText += '</ol>';
                inOrderedList = false;
            }
            if (inUnorderedList) {
                formattedText += '</ul>';
                inUnorderedList = false;
            }
            if (trimmedLine) {
                formattedText += `<p>${trimmedLine}</p>`;
            }
        }
    });

    // Close any open lists
    if (inOrderedList) formattedText += '</ol>';
    if (inUnorderedList) formattedText += '</ul>';

    return formattedText || '<p>Ответ без перечисления.</p>';
}
