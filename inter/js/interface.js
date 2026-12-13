"use strict";

const $ = (id) => document.getElementById(id);
const fileInput = $("fileInput");
const dropZone = $("dropZone");
const canvas = $("mapCanvas");
const context = canvas.getContext("2d", { willReadFrequently: true });
const explorationCanvas = document.createElement("canvas");
const explorationCtx = explorationCanvas.getContext("2d");

const state = {
  file: null,
  image: null,
  imageData: null,
  result: null,
  zoom: 1,
  currentStep: 0,
  explorationPainted: 0,
  timer: null,
  playing: false,
};

function setStatus(message, type = "") {
  $("statusBar").className = `status-bar ${type}`.trim();
  $("statusText").textContent = message;
}

async function loadExample() {
  const example = $("exampleChoice").value;
  if (!example) {
    setStatus("Escolha um exemplo pronto na lista.", "error");
    return;
  }
  setStatus("Carregando o exemplo…", "processing");
  $("loadExampleButton").disabled = true;
  try {
    const response = await fetch(`exemplos/${encodeURIComponent(example)}`);
    if (!response.ok) throw new Error("Não foi possível carregar o bitmap de exemplo.");
    const bitmap = await response.blob();
    handleFile(new File([bitmap], example, { type: "image/bmp" }));
  } catch (error) {
    setStatus(error instanceof Error ? error.message : "Falha ao carregar o exemplo.", "error");
  } finally {
    $("loadExampleButton").disabled = false;
  }
}

function classify(r, g, b) {
  if (Math.max(r, g, b) < 80) return 1; // parede
  if (r > 140 && g < 110 && b < 110) return 2; // equipamento
  if (g > 140 && r < 110 && b < 110) return 3; // manutenção
  return 0; // espaço livre
}

function handleFile(file) {
  if (!file) return;
  if (!file.name.toLowerCase().endsWith(".bmp")) {
    setStatus("Escolha uma imagem no formato BMP.", "error");
    return;
  }

  clearResult();
  state.file = file;
  state.image = null;
  $("processButton").disabled = true;
  $("resetButton").disabled = true;
  $("fileName").textContent = file.name;
  setStatus("Carregando o bitmap…", "processing");
  const url = URL.createObjectURL(file);
  const image = new Image();
  image.onload = () => {
    URL.revokeObjectURL(url);
    state.image = image;
    canvas.width = image.naturalWidth;
    canvas.height = image.naturalHeight;
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0);
    canvas.hidden = false;
    $("mapViewport").classList.add("has-image");
    $("fileName").textContent = file.name;
    $("dimensions").textContent = `${canvas.width.toLocaleString("pt-BR")} × ${canvas.height.toLocaleString("pt-BR")}`;
    $("vertices").textContent = (canvas.width * canvas.height).toLocaleString("pt-BR");
    $("edges").textContent = "—";
    $("mapCaption").textContent = `${file.name} · ${canvas.width} × ${canvas.height} pixels`;
    $("processButton").disabled = false;
    $("resetButton").disabled = false;
    fitImage();
    setStatus("Imagem carregada. Clique em Encontrar rota.", "success");
  };
  image.onerror = () => {
    URL.revokeObjectURL(url);
    setStatus("O navegador não conseguiu abrir esse bitmap.", "error");
  };
  image.src = url;
}

function fitImage() {
  if (!state.image) return;
  const availableWidth = Math.max(120, $("mapViewport").clientWidth - 40);
  const availableHeight = Math.max(120, $("mapViewport").clientHeight - 40);
  state.zoom = Math.max(0.1, Math.min(availableWidth / canvas.width, availableHeight / canvas.height, 50));
  updateZoom();
}

function updateZoom() {
  if (!canvas.width) return;
  canvas.style.width = `${Math.max(1, Math.round(canvas.width * state.zoom))}px`;
  canvas.style.height = `${Math.max(1, Math.round(canvas.height * state.zoom))}px`;
  $("zoomLabel").textContent = `${Math.round(state.zoom * 100)}%`;
}

function scanPixels() {
  const width = canvas.width;
  const height = canvas.height;
  const data = context.getImageData(0, 0, width, height).data;
  const cells = new Uint8Array(width * height);
  const destinations = new Uint8Array(width * height);
  const origins = [];

  for (let pixel = 0, offset = 0; pixel < cells.length; pixel++, offset += 4) {
    const kind = classify(data[offset], data[offset + 1], data[offset + 2]);
    cells[pixel] = kind;
    if (kind === 2) origins.push(pixel);
    else if (kind === 3) destinations[pixel] = 1;
  }
  if (!origins.length) throw new Error("Não encontrei o pixel vermelho do equipamento.");
  if (!destinations.includes(1)) throw new Error("Não encontrei a região verde de manutenção.");
  return { width, height, cells, origins, destinations };
}

function findShortestRoute(grid) {
  const { width, height, cells, origins, destinations } = grid;
  const count = width * height;
  const parent = new Int32Array(count);
  parent.fill(-2); // -2 = ainda não visitado; -1 = início
  const queue = new Int32Array(count);
  const visited = new Int32Array(count);
  let visitedCount = 0;
  let tail = 0;
  let head = 0;
  for (const origin of origins) {
    parent[origin] = -1;
    queue[tail++] = origin;
  }

  let target = -1;
  while (head < tail) {
    const current = queue[head++];
    visited[visitedCount++] = current;
    if (destinations[current]) { target = current; break; }
    const row = Math.floor(current / width);
    const column = current - row * width;

    let next;
    if (row > 0) {
      next = current - width;
      if (cells[next] !== 1 && parent[next] === -2) { parent[next] = current; queue[tail++] = next; }
    }
    if (column + 1 < width) {
      next = current + 1;
      if (cells[next] !== 1 && parent[next] === -2) { parent[next] = current; queue[tail++] = next; }
    }
    if (row + 1 < height) {
      next = current + width;
      if (cells[next] !== 1 && parent[next] === -2) { parent[next] = current; queue[tail++] = next; }
    }
    if (column > 0) {
      next = current - 1;
      if (cells[next] !== 1 && parent[next] === -2) { parent[next] = current; queue[tail++] = next; }
    }
  }

  const visitedNodes = visited.subarray(0, visitedCount);
  if (target === -1) return { path: null, visited: visitedNodes, edges: countEdges(grid) };
  const path = [];
  for (let node = target; node !== -1; node = parent[node]) path.push(node);
  path.reverse();
  return { path, visited: visitedNodes, edges: countEdges(grid) };
}

function countEdges(grid) {
  const { width, height, cells } = grid;
  let degreeSum = 0;
  for (let node = 0; node < cells.length; node++) {
    if (cells[node] === 1) continue;
    const row = Math.floor(node / width);
    if (row > 0 && cells[node - width] !== 1) degreeSum++;
    if (node % width < width - 1 && cells[node + 1] !== 1) degreeSum++;
    if (row + 1 < height && cells[node + width] !== 1) degreeSum++;
    if (node % width > 0 && cells[node - 1] !== 1) degreeSum++;
  }
  return Math.floor(degreeSum / 2);
}

function directions(path, width) {
  if (!path) return [];
  const steps = [];
  for (let i = 1; i < path.length; i++) {
    const difference = path[i] - path[i - 1];
    steps.push(difference === -width ? "↑" : difference === 1 ? "→" : difference === width ? "↓" : "←");
  }
  return steps;
}

function summarize(steps) {
  if (!steps.length) return "0 movimentos";
  const groups = [];
  let arrow = steps[0];
  let amount = 1;
  for (let i = 1; i < steps.length; i++) {
    if (steps[i] === arrow) amount++;
    else { groups.push(`${arrow} × ${amount}`); arrow = steps[i]; amount = 1; }
  }
  groups.push(`${arrow} × ${amount}`);
  return groups.join("   ");
}

function isExplorationEnabled() {
  return Boolean($("showExploration")?.checked);
}

function getTotalFrames() {
  if (!state.result) return 0;
  const visitedLen = isExplorationEnabled() ? (state.result.visited?.length || 0) : 0;
  const pathLen = state.result.path?.length || 0;
  return visitedLen + pathLen;
}

function resetExplorationBuffer() {
  if (!state.image) return;
  explorationCanvas.width = canvas.width;
  explorationCanvas.height = canvas.height;
  explorationCtx.clearRect(0, 0, canvas.width, canvas.height);
  explorationCtx.drawImage(state.image, 0, 0);
  state.explorationPainted = 0;
}

function updateExplorationBuffer(targetCount) {
  if (!state.image || !state.result?.visited) return;
  const { visited, grid } = state.result;
  const clamped = Math.max(0, Math.min(targetCount, visited.length));
  if (
    explorationCanvas.width !== canvas.width ||
    explorationCanvas.height !== canvas.height ||
    clamped < state.explorationPainted
  ) {
    resetExplorationBuffer();
  }
  if (clamped > state.explorationPainted) {
    explorationCtx.fillStyle = "#8cc8ff";
    const width = grid.width;
    const cells = grid.cells;
    for (let i = state.explorationPainted; i < clamped; i++) {
      const node = visited[i];
      if (cells[node] !== 0) continue;
      explorationCtx.fillRect(node % width, Math.floor(node / width), 1, 1);
    }
    state.explorationPainted = clamped;
  }
}

function drawRoute(path, currentIndex = -1, exploredCount = 0, partialPath = false) {
  if (!state.image) return;
  context.clearRect(0, 0, canvas.width, canvas.height);
  if (exploredCount > 0 && state.result?.visited) {
    updateExplorationBuffer(exploredCount);
    context.drawImage(explorationCanvas, 0, 0);
  } else {
    context.drawImage(state.image, 0, 0);
  }
  if (!path?.length) return;

  const limit = partialPath && currentIndex >= 0
    ? Math.min(currentIndex + 1, path.length)
    : path.length;

  context.fillStyle = "#2768e8";
  for (let i = 1; i < limit; i++) {
    if (i === path.length - 1) continue;
    const node = path[i];
    context.fillRect(node % canvas.width, Math.floor(node / canvas.width), 1, 1);
  }
  if (currentIndex >= 0) {
    const node = path[Math.min(currentIndex, path.length - 1)];
    context.fillStyle = "#f49a37";
    context.fillRect(node % canvas.width, Math.floor(node / canvas.width), 1, 1);
  }
}

function showRoute(steps) {
  if (!state.result.path) {
    $("routeOutput").textContent = "Não existe caminho entre o equipamento e a área de manutenção.";
    return;
  }
  $("routeOutput").textContent = steps.length
    ? `Total: ${steps.length} movimentos\n\nResumo: ${summarize(steps)}\n\nSequência completa:\n${steps.join(" ")}`
    : "O equipamento já está na área de manutenção (0 movimentos).";
}

function enableSimulation(enabled) {
  $("playButton").disabled = !enabled;
  $("pauseButton").disabled = true;
  $("restartButton").disabled = !enabled;
  $("progress").disabled = !enabled;
  $("speedSelect").disabled = !enabled;
}

function pauseSimulation() {
  clearTimeout(state.timer);
  state.timer = null;
  state.playing = false;
  $("playButton").disabled = getTotalFrames() <= 1;
  $("pauseButton").disabled = true;
}

function renderFinalOverview() {
  if (!state.result) return;
  const explored = isExplorationEnabled() ? (state.result.visited?.length || 0) : 0;
  drawRoute(state.result.path, -1, explored, false);
}

function renderStep() {
  if (!state.result) return;
  const totalFrames = getTotalFrames();
  if (totalFrames === 0) {
    drawRoute(null, -1, 0, false);
    $("progress").value = 0;
    $("stepLabel").textContent = "Passo 0 de 0";
    return;
  }

  state.currentStep = Math.max(0, Math.min(state.currentStep, totalFrames - 1));
  $("progress").value = state.currentStep;

  if (isExplorationEnabled()) {
    const visited = state.result.visited;
    const visitedLen = visited.length;
    if (state.currentStep < visitedLen) {
      const shown = state.currentStep + 1;
      drawRoute(null, -1, shown, false);
      if (Math.max(canvas.width, canvas.height) < 200) {
        const node = visited[state.currentStep];
        if (state.result.grid.cells[node] === 0) {
          context.fillStyle = "#f49a37";
          context.fillRect(node % canvas.width, Math.floor(node / canvas.width), 1, 1);
        }
      }
      $("stepLabel").textContent = `Explorando BFS: ${shown.toLocaleString("pt-BR")} de ${visitedLen.toLocaleString("pt-BR")} nós`;
      return;
    }

    const routeStep = state.currentStep - visitedLen;
    drawRoute(state.result.path, routeStep, visitedLen, true);
    const totalSteps = Math.max(0, state.result.path.length - 1);
    $("stepLabel").textContent = `Rota: passo ${routeStep.toLocaleString("pt-BR")} de ${totalSteps.toLocaleString("pt-BR")}`;
    return;
  }

  drawRoute(state.result.path, state.currentStep, 0, false);
  const totalSteps = Math.max(0, state.result.path.length - 1);
  $("stepLabel").textContent = `Passo ${state.currentStep.toLocaleString("pt-BR")} de ${totalSteps.toLocaleString("pt-BR")}`;
}

function getSimulationStepConfig() {
  const speed = Number($("speedSelect").value) || 1;
  if (isExplorationEnabled() && state.currentStep < state.result.visited.length) {
    const visitedLen = state.result.visited.length;
    if (visitedLen <= 150) {
      return { jump: 1, delay: Math.max(16, 95 / speed) };
    }
    const jump = Math.max(1, Math.round((visitedLen / 220) * speed));
    return { jump, delay: 25 };
  }

  const pathLen = state.result.path?.length || 0;
  if (pathLen <= 120) {
    return { jump: 1, delay: Math.max(16, 110 / speed) };
  }
  const jump = Math.max(1, Math.round((pathLen / 240) * speed));
  return { jump, delay: 25 };
}

function advanceSimulation() {
  const totalFrames = getTotalFrames();
  if (!state.playing || totalFrames === 0) return;
  if (state.currentStep >= totalFrames - 1) {
    pauseSimulation();
    if (state.result.path) {
      setStatus("Simulação concluída: o destino foi alcançado.", "success");
    } else {
      setStatus("Exploração concluída: todos os nós alcançáveis foram visitados sem encontrar destino.", "error");
    }
    return;
  }
  const { jump, delay } = getSimulationStepConfig();
  const visitedLen = isExplorationEnabled() ? (state.result.visited?.length || 0) : 0;
  state.timer = setTimeout(() => {
    if (visitedLen > 0 && state.currentStep < visitedLen - 1) {
      state.currentStep = Math.min(visitedLen - 1, state.currentStep + jump);
    } else if (visitedLen > 0 && state.currentStep === visitedLen - 1 && visitedLen < totalFrames) {
      state.currentStep = visitedLen;
    } else {
      state.currentStep = Math.min(totalFrames - 1, state.currentStep + jump);
    }
    renderStep();
    advanceSimulation();
  }, delay);
}

function syncSimulationMode() {
  if (!state.result) return;
  pauseSimulation();
  const totalFrames = getTotalFrames();
  state.currentStep = 0;
  $("progress").max = Math.max(0, totalFrames - 1);
  $("progress").value = 0;
  enableSimulation(totalFrames > 1);
  renderFinalOverview();
  if (isExplorationEnabled()) {
    const visitedLen = state.result.visited.length;
    $("stepLabel").textContent = `Pronto: ${visitedLen.toLocaleString("pt-BR")} nós na BFS${state.result.path ? ` + ${Math.max(0, state.result.path.length - 1)} passos` : ""}`;
  } else if (state.result.path) {
    $("stepLabel").textContent = `Passo 0 de ${Math.max(0, state.result.path.length - 1)}`;
  } else {
    $("stepLabel").textContent = "Sem caminho";
  }
}

function clearResult() {
  pauseSimulation();
  state.result = null;
  state.explorationPainted = 0;
  $("edges").textContent = "—";
  $("distance").textContent = "—";
  $("elapsed").textContent = "—";
  $("routeOutput").textContent = "As setas do caminho serão exibidas aqui após o processamento.";
  for (const id of ["downloadText", "downloadImage"]) $(id).disabled = true;
  enableSimulation(false);
  $("progress").max = 0;
  $("progress").value = 0;
  $("stepLabel").textContent = "Passo 0 de 0";
}

function processImage() {
  if (!state.file || !state.image) return;
  clearResult();
  context.drawImage(state.image, 0, 0);
  setStatus("Classificando pixels e executando busca em largura…", "processing");
  $("processButton").disabled = true;
  requestAnimationFrame(() => {
    try {
      const start = performance.now();
      const grid = scanPixels();
      const found = findShortestRoute(grid);
      const elapsed = performance.now() - start;
      const steps = directions(found.path, grid.width);
      state.result = { ...found, steps, grid, elapsed };
      state.currentStep = 0;
      resetExplorationBuffer();

      $("edges").textContent = found.edges.toLocaleString("pt-BR");
      $("elapsed").textContent = `${elapsed.toFixed(1).replace(".", ",")} ms`;
      $("downloadText").disabled = false;
      $("downloadImage").disabled = false;
      showRoute(steps);
      syncSimulationMode();

      if (found.path) {
        $("distance").textContent = `${steps.length.toLocaleString("pt-BR")} passos`;
        setStatus(`Rota encontrada com ${steps.length.toLocaleString("pt-BR")} movimentos mínimos (${found.visited.length.toLocaleString("pt-BR")} nós explorados).`, "success");
      } else {
        $("distance").textContent = "Sem caminho";
        setStatus(`A manutenção não é alcançável (${found.visited.length.toLocaleString("pt-BR")} nós explorados).`, "error");
      }
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Falha ao processar a planta.", "error");
    } finally {
      $("processButton").disabled = !state.image;
    }
  });
}

function resetInterface() {
  clearResult();
  state.file = null;
  state.image = null;
  state.imageData = null;
  fileInput.value = "";
  $("fileName").textContent = "Nenhum arquivo selecionado";
  $("dimensions").textContent = "—";
  $("vertices").textContent = "—";
  $("mapCaption").textContent = "Carregue uma planta para começar";
  canvas.hidden = true;
  canvas.width = 0;
  canvas.height = 0;
  canvas.style.width = "";
  canvas.style.height = "";
  $("emptyState").hidden = false;
  $("mapViewport").classList.remove("has-image");
  $("processButton").disabled = true;
  $("resetButton").disabled = true;
  state.zoom = 1;
  $("zoomLabel").textContent = "100%";
  setStatus("Aguardando uma imagem.");
}

function downloadText() {
  if (!state.result) return;
  const { file, result } = state;
  const steps = result.steps;
  const report = [
    "TRABALHO PRÁTICO I · AEDS III",
    "Busca em largura em uma planta bitmap",
    "Autores:",
    "Fábio Salvador Profeta de Andrade",
    "Leandro Barbosa Pessoa Alvez",
    "",
    `Arquivo: ${file.name}`,
    `Dimensões: ${result.grid.width} × ${result.grid.height}`,
    `Vértices: ${(result.grid.width * result.grid.height).toLocaleString("pt-BR")}`,
    `Arestas: ${result.edges.toLocaleString("pt-BR")}`,
    `Tempo: ${result.elapsed.toFixed(2)} ms`,
    `Rota encontrada: ${result.path ? "sim" : "não"}`,
    `Distância: ${result.path ? `${steps.length} passos` : "sem caminho"}`,
    "",
    "RESUMO DA ROTA",
    result.path ? summarize(steps) : "Não existe rota.",
    "",
    "SEQUÊNCIA COMPLETA",
    result.path ? steps.join(" ") : "Não existe rota.",
  ].join("\n");
  downloadBlob(new Blob([report], { type: "text/plain;charset=utf-8" }), `resultado_${file.name.replace(/\.bmp$/i, "")}.txt`);
}

function downloadImage() {
  if (!state.result) return;
  canvas.toBlob((blob) => {
    if (blob) downloadBlob(blob, `rota_${state.file.name.replace(/\.bmp$/i, "")}.png`);
    else setStatus("Não foi possível exportar a imagem.", "error");
  }, "image/png");
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

$("chooseButton").addEventListener("click", () => fileInput.click());
$("loadExampleButton").addEventListener("click", loadExample);
dropZone.addEventListener("click", (event) => { if (event.target !== $("chooseButton")) fileInput.click(); });
dropZone.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); fileInput.click(); } });
fileInput.addEventListener("change", () => handleFile(fileInput.files?.[0]));
for (const eventName of ["dragenter", "dragover"]) dropZone.addEventListener(eventName, (event) => { event.preventDefault(); dropZone.classList.add("drag-active"); });
for (const eventName of ["dragleave", "drop"]) dropZone.addEventListener(eventName, (event) => { event.preventDefault(); dropZone.classList.remove("drag-active"); });
dropZone.addEventListener("drop", (event) => handleFile(event.dataTransfer?.files?.[0]));
$("processButton").addEventListener("click", processImage);
$("resetButton").addEventListener("click", resetInterface);
$("zoomIn").addEventListener("click", () => { if (state.image) { state.zoom = Math.min(50, state.zoom * 1.25); updateZoom(); } });
$("zoomOut").addEventListener("click", () => { if (state.image) { state.zoom = Math.max(0.1, state.zoom / 1.25); updateZoom(); } });
$("zoomFit").addEventListener("click", fitImage);
$("playButton").addEventListener("click", () => {
  const totalFrames = getTotalFrames();
  if (totalFrames <= 1 || state.playing) return;
  if (state.currentStep >= totalFrames - 1) state.currentStep = 0;
  state.playing = true;
  $("playButton").disabled = true;
  $("pauseButton").disabled = false;
  renderStep();
  setStatus(
    isExplorationEnabled()
      ? "Simulando a exploração da BFS e o deslocamento…"
      : "Simulando o deslocamento do equipamento…",
    "processing",
  );
  advanceSimulation();
});
$("pauseButton").addEventListener("click", () => { pauseSimulation(); setStatus("Simulação pausada."); });
$("restartButton").addEventListener("click", () => { pauseSimulation(); state.currentStep = 0; renderStep(); setStatus("Simulação reiniciada.", "success"); });
$("showExploration").addEventListener("change", () => { syncSimulationMode(); });
$("progress").addEventListener("input", () => { pauseSimulation(); state.currentStep = Number($("progress").value); renderStep(); });
$("speedSelect").addEventListener("change", () => { if (state.playing) { clearTimeout(state.timer); advanceSimulation(); } });
$("downloadText").addEventListener("click", downloadText);
$("downloadImage").addEventListener("click", downloadImage);
window.addEventListener("resize", () => { if (state.image) fitImage(); });
