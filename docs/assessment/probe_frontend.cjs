// Execute existing offline logic with minimal boot stubs; no browser or network.
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const html = fs.readFileSync(path.resolve(__dirname, '../../demo/frontend/index.html'), 'utf8');
const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)][0][1];
const context = vm.createContext({
  document: { addEventListener() {} },
  THREE: { Vector3: class Vector3 {} },
});
vm.runInContext(script, context);
const result = vm.runInContext(`(() => {
  state.culprit = 'Dorian';
  state.npcs.Dorian = {...NPC_CONFIG.Dorian, isCulprit: true,
    emotions: new EmotionEngine(NPC_CONFIG.Dorian, true), memory: new MemoryStore()};
  state.relationshipGraph = new RelationshipGraph(Object.keys(NPC_CONFIG));
  try {
    return {response: generateOfflineResponse('Dorian', 'Hello')};
  } catch (error) {
    return {first_generic_culprit_dialogue: error.name + ': ' + error.message};
  }
})()`, context);
console.log(JSON.stringify(result, null, 2));
