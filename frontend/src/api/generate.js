import apiClient from "./client";

/**
 * Kicks off a one-shot "Generate blog" run (POST /api/generate/start),
 * mirroring bwa_frontend.py's sidebar_state.generate_now_clicked branch.
 * Returns the job_id to subscribe to via streamGenerateEvents().
 */
export async function startGenerate(payload) {
  const { data } = await apiClient.post("/api/generate/start", payload);
  return data.job_id;
}

export async function fetchGenerateResult(jobId) {
  const { data } = await apiClient.get(`/api/generate/${jobId}/result`);
  return data;
}

export function downloadUrl(jobId, kind) {
  // kind: "markdown" | "docx" | "bundle"
  const base = apiClient.defaults.baseURL || "";
  return `${base}/api/generate/${jobId}/download/${kind}`;
}

/**
 * Subscribes to the SSE progress stream for a job, deliberately NOT
 * using the browser's native EventSource -- EventSource auto-retries
 * on any hiccup and can't easily be told "this job is done, stop", which
 * risks re-draining (or missing) events against this API's one-shot,
 * single-consumer queue (see api/routes_generate.py's docstring). A
 * manual fetch() + ReadableStream reader gives full control: exactly
 * one connection, closed the moment a terminal event arrives.
 *
 * onEvent(event) fires for every parsed SSE frame -- event.type is one
 * of "step" | "tick" | "token" | "done" | "error" (see
 * api/job_manager.py's _run() for the exact shapes). Returns an
 * AbortController the caller can use to cancel early (e.g. component
 * unmount).
 */
export function streamGenerateEvents(jobId, onEvent, { onOpenError } = {}) {
  const controller = new AbortController();

  (async () => {
    let response;
    try {
      response = await fetch(`${apiClient.defaults.baseURL || ""}/api/generate/${jobId}/stream`, {
        signal: controller.signal,
        headers: { Accept: "text/event-stream" },
      });
    } catch (err) {
      if (err.name !== "AbortError") onOpenError?.(err);
      return;
    }

    if (!response.ok || !response.body) {
      onOpenError?.(new Error(`Stream request failed (${response.status})`));
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    try {
      // SSE frames are separated by a blank line; each frame's payload
      // line starts with "data: ". Buffer across chunk boundaries since
      // a single fetch chunk can split a frame (or contain several).
      // eslint-disable-next-line no-constant-condition
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        let sepIndex;
        // eslint-disable-next-line no-cond-assign
        while ((sepIndex = buffer.indexOf("\n\n")) !== -1) {
          const frame = buffer.slice(0, sepIndex);
          buffer = buffer.slice(sepIndex + 2);
          const line = frame.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          try {
            const event = JSON.parse(line.slice("data: ".length));
            onEvent(event);
          } catch {
            // A malformed frame shouldn't kill the whole stream -- skip it.
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") onOpenError?.(err);
    }
  })();

  return controller;
}
