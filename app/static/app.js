const state = {
  mediaRecorder: null,
  stream: null,
  chunks: [],
  mimeType: "",
  audioBlob: null,
  timerId: null,
  startedAt: null,
  latestReport: null,
};

const recordButton = document.querySelector("#record-button");
const uploadButton = document.querySelector("#upload-button");
const resetButton = document.querySelector("#reset-button");
const sampleButton = document.querySelector("#sample-button");
const timer = document.querySelector("#recording-timer");
const networkStatus = document.querySelector("#network-status");
const recordingStatus = document.querySelector("#recording-status");
const progressCard = document.querySelector("#progress-card");
const resultCard = document.querySelector("#result-card");
const errorCard = document.querySelector("#error-card");
const errorMessage = document.querySelector("#error-message");
const reportOutput = document.querySelector("#report-output");
const transcriptOutput = document.querySelector("#transcript-output");
const structuredOutput = document.querySelector("#structured-output");
const copyButton = document.querySelector("#copy-button");
const shareButton = document.querySelector("#share-button");

function setOnlineState() {
  networkStatus.textContent = navigator.onLine ? "オンライン" : "オフライン";
}

function formatSeconds(totalSeconds) {
  const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, "0");
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  return `${minutes}:${seconds}`;
}

function resetTimer() {
  clearInterval(state.timerId);
  state.timerId = null;
  state.startedAt = null;
  timer.textContent = "00:00";
}

function startTimer() {
  state.startedAt = Date.now();
  state.timerId = window.setInterval(() => {
    const elapsed = Math.floor((Date.now() - state.startedAt) / 1000);
    timer.textContent = formatSeconds(elapsed);
  }, 250);
}

function setStepDone(stepId) {
  const step = document.querySelector(`#${stepId}`);
  if (step) {
    step.classList.add("done");
  }
}

function resetProgress() {
  for (const id of ["step-upload", "step-transcribe", "step-structure"]) {
    document.querySelector(`#${id}`)?.classList.remove("done");
  }
}

function showError(message) {
  errorMessage.textContent = message;
  errorCard.classList.remove("hidden");
}

function hideError() {
  errorCard.classList.add("hidden");
  errorMessage.textContent = "";
}

function resetRecordingData() {
  state.audioBlob = null;
  state.chunks = [];
  uploadButton.disabled = true;
  resetButton.disabled = true;
  recordingStatus.textContent = "待機中";
}

function setActionButtonsDisabled(disabled) {
  uploadButton.disabled = disabled || !state.audioBlob;
  resetButton.disabled = disabled || !state.audioBlob;
  sampleButton.disabled = disabled;
  recordButton.disabled = disabled;
}

function pickMimeType() {
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4",
    "audio/mpeg",
  ];

  for (const mimeType of candidates) {
    if (window.MediaRecorder && MediaRecorder.isTypeSupported(mimeType)) {
      return mimeType;
    }
  }

  return "";
}

async function startRecording() {
  hideError();
  resultCard.classList.add("hidden");
  progressCard.classList.add("hidden");

  if (!navigator.mediaDevices?.getUserMedia) {
    showError("このブラウザでは録音機能を利用できません。");
    return;
  }

  try {
    state.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.mimeType = pickMimeType();
    state.chunks = [];
    state.mediaRecorder = state.mimeType
      ? new MediaRecorder(state.stream, { mimeType: state.mimeType })
      : new MediaRecorder(state.stream);

    state.mediaRecorder.addEventListener("dataavailable", (event) => {
      if (event.data && event.data.size > 0) {
        state.chunks.push(event.data);
      }
    });

    state.mediaRecorder.addEventListener("stop", () => {
      state.audioBlob = new Blob(state.chunks, {
        type: state.mimeType || "audio/webm",
      });
      uploadButton.disabled = false;
      resetButton.disabled = false;
      recordingStatus.textContent = "録音完了";
    });

    state.mediaRecorder.start();
    recordButton.classList.add("recording");
    recordingStatus.textContent = "録音中";
    startTimer();
  } catch (error) {
    showError(error.message || "録音を開始できませんでした。");
  }
}

function stopRecording() {
  if (!state.mediaRecorder) {
    return;
  }

  state.mediaRecorder.stop();
  state.stream?.getTracks().forEach((track) => track.stop());
  state.stream = null;
  state.mediaRecorder = null;
  recordButton.classList.remove("recording");
  resetTimer();
}

function toggleRecording() {
  if (state.mediaRecorder?.state === "recording") {
    stopRecording();
  } else {
    resetRecordingData();
    startRecording();
  }
}

function guessExtension(mimeType) {
  if (mimeType.includes("mp4")) return "m4a";
  if (mimeType.includes("mpeg")) return "mp3";
  return "webm";
}

async function uploadRecording() {
  if (!state.audioBlob) {
    return;
  }

  return uploadAudioBlob(state.audioBlob, `recording.${guessExtension(state.audioBlob.type || state.mimeType || "audio/webm")}`);
}

async function uploadAudioBlob(audioBlob, filename) {
  hideError();
  resetProgress();
  progressCard.classList.remove("hidden");
  resultCard.classList.add("hidden");
  setActionButtonsDisabled(true);

  const formData = new FormData();
  formData.append("audio", audioBlob, filename);
  setStepDone("step-upload");

  try {
    const response = await fetch("/api/reports", {
      method: "POST",
      body: formData,
    });

    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "日報の作成に失敗しました。");
    }

    setStepDone("step-transcribe");
    setStepDone("step-structure");
    state.latestReport = payload;
    reportOutput.value = payload.formatted_report;
    transcriptOutput.textContent = payload.transcript;
    structuredOutput.textContent = JSON.stringify(payload.structured, null, 2);
    resultCard.classList.remove("hidden");
    recordingStatus.textContent = "日報を更新しました";
  } catch (error) {
    showError(error.message || "送信に失敗しました。");
  } finally {
    setActionButtonsDisabled(false);
  }
}

async function runSampleAudio() {
  hideError();
  resetRecordingData();
  resetTimer();
  recordingStatus.textContent = "サンプル音声を読み込み中";

  try {
    const response = await fetch("/static/samples/sample-normal.wav");
    if (!response.ok) {
      throw new Error("サンプル音声を取得できませんでした。");
    }

    const blob = await response.blob();
    recordingStatus.textContent = "サンプル音声を送信中";
    await uploadAudioBlob(blob, "sample-normal.wav");
  } catch (error) {
    showError(error.message || "サンプル音声の実行に失敗しました。");
    recordingStatus.textContent = "待機中";
  }
}

async function copyReport() {
  try {
    await navigator.clipboard.writeText(reportOutput.value);
    recordingStatus.textContent = "日報をコピーしました";
  } catch (_) {
    showError("コピーに失敗しました。");
  }
}

async function shareReport() {
  const text = reportOutput.value;
  if (!text) {
    return;
  }

  if (!navigator.share) {
    showError("この端末では共有 API を利用できません。");
    return;
  }

  try {
    await navigator.share({
      title: "現場日報",
      text,
    });
  } catch (_) {
    /* noop */
  }
}

async function loadHealth() {
  try {
    const response = await fetch("/api/health");
    const payload = await response.json();
    if (payload.mock_ai) {
      recordingStatus.textContent = "モック AI で動作中";
    }
  } catch (_) {
    showError("サーバーに接続できません。");
  }
}

function registerServiceWorker() {
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      /* noop */
    });
  }
}

recordButton.addEventListener("click", toggleRecording);
uploadButton.addEventListener("click", uploadRecording);
resetButton.addEventListener("click", () => {
  hideError();
  resetRecordingData();
  resetTimer();
  resultCard.classList.add("hidden");
  progressCard.classList.add("hidden");
});
sampleButton.addEventListener("click", runSampleAudio);
copyButton.addEventListener("click", copyReport);
shareButton.addEventListener("click", shareReport);

window.addEventListener("online", setOnlineState);
window.addEventListener("offline", setOnlineState);

setOnlineState();
loadHealth();
registerServiceWorker();
