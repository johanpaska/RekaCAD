const vscode = require("vscode");
const assert = require("node:assert/strict");
exports.run = async () => {
  const root = vscode.workspace.workspaceFolders[0].uri;
  for (const file of ["examples/advanced/IM-201.json", "samples/PL-104/Rev-A/model.step"]) {
    const uri = vscode.Uri.joinPath(root,file);
    const ready = await vscode.commands.executeCommand("rekacad.preview",uri);
    assert.equal(ready,true,file);
    await vscode.commands.executeCommand("workbench.action.closeActiveEditor");
  }
};
