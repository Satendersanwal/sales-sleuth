async function errorMessage(response) {
  try {
    const { detail } = await response.json();
    if (typeof detail === "string") return detail;
  } catch {
    // The body was not JSON.
  }
  return `The server returned an error (${response.status}).`;
}

export async function getJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.json();
}

/** Ask a question and call onEvent for each step the agent reports. */
export async function ask(question, onEvent, signal) {
  const response = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!response.ok) throw new Error(await errorMessage(response));

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finished = false;

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const messages = buffer.split("\n\n");
    buffer = messages.pop(); // the last piece may be incomplete
    for (const message of messages) {
      if (!message.startsWith("data: ")) continue;
      const event = JSON.parse(message.slice(6));
      if (event.type === "answer" || event.type === "error") finished = true;
      onEvent(event);
    }
  }

  if (!finished) throw new Error("The connection closed before the agent finished. Please try again.");
}
