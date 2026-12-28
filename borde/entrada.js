import wasm from "../target/borde.wasm";
import { createWorker } from "../vendor/blood-web/js/blood-worker.js";

export default createWorker(wasm);
