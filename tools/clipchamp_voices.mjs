// Clipchamp shows the voice name above a description such as "Warm, Engaging, Deep".
async function voiceInput(p) {
  const fields = p.locator('input[type=text]:visible');
  return fields.nth((await fields.count()) > 1 ? 1 : 0);
}

async function openOptions(p, input) {
  const options = p.locator('[role=option]:visible');
  if (!await options.count()) await input.click();
  await options.first().waitFor({timeout: 8000});
  return options;
}

function namesOf(elements) {
  return elements.map(el => el.innerText.trim().split(/\r?\n/)[0].replace(/\s+/g, ' '));
}

export async function listVoices(p) {
  const input = await voiceInput(p);
  const fields = p.locator('input[type=text]:visible');
  const languageField = (await fields.count()) > 1 ? fields.first() : null;
  const voices = new Set();
  try {
    const options = await openOptions(p, input);
    await options.nth(1).waitFor({timeout: 8000});
    // Scroll the actual popup in case Clipchamp renders just the visible rows.
    for (let step = 0; step < 250; step++) {
      await p.waitForTimeout(120);
      for (const name of await options.evaluateAll(namesOf)) if (name) voices.add(name);
      const done = await options.first().evaluate((option, step) => {
        for (let box = option.parentElement; box && box !== document.body; box = box.parentElement) {
          if (box.scrollHeight <= box.clientHeight || !/auto|scroll/.test(getComputedStyle(box).overflowY)) continue;
          if (!step) box.scrollTop = 0;
          else if (box.scrollTop + box.clientHeight >= box.scrollHeight - 1) return true;
          else box.scrollTop += Math.max(1, box.clientHeight * 0.8);
          return false;
        }
        return true;
      }, step);
      if (done) return {voices: [...voices], language: await languageField?.inputValue() || ''};
    }
    throw new Error('Clipchamp voice list did not finish loading');
  } finally {
    await p.keyboard.press('Escape');
  }
}

export async function setVoice(p, name) {
  const input = await voiceInput(p);
  const wanted = name.trim().toLowerCase();
  if ((await input.inputValue()).toLowerCase() === wanted) return name;
  try {
    const options = await openOptions(p, input);
    let names = await options.evaluateAll(namesOf);
    if (!names.some(n => n.toLowerCase() === wanted)) {
      await input.fill(name);
      await p.waitForTimeout(600);
      names = await options.evaluateAll(namesOf);
    }
    let index = names.findIndex(n => n.toLowerCase() === wanted);
    // Older CLI commands also accept a unique abbreviation ("Fable Turbo").
    if (index < 0) {
      const matches = names.filter(n => n.toLowerCase().startsWith(wanted + ' '));
      if (matches.length !== 1) throw new Error('voice not in list or ambiguous: ' + name);
      index = names.indexOf(matches[0]);
    }
    await options.nth(index).click();
    await p.waitForTimeout(500);
    const got = await input.inputValue();
    if (got.toLowerCase() !== names[index].toLowerCase()) throw new Error('unexpected voice: ' + got);
    return got;
  } catch (error) {
    await p.keyboard.press('Escape');
    throw error;
  }
}
