// Each array is a paragraph. A newline starts a line within it. A [text, href] pair is a link.
const DEDICATION = [
  ['Dedicated to my father, James E. Vause Jr.,\nChief Warrant Officer 4, U.S. Army (Retired).'],
  ['173rd Airborne Brigade, 82nd Airborne Division, 2nd Armored Division, 55th Aviation Unit “Dragon Flight”, 2nd Armored Cavalry Regiment, 10th Mountain Division'],
  ['And to my grandfather, James E. Vause Sr. (1919–2000),\nMaster Sergeant, U.S. Army.'],
  ['Captured at ', ['Sidi Bou Zid', '#sidi-bou-zid'],
    ', February 14, 1943, while serving with the 17th Field Artillery, and held as a prisoner of war until 1945.\nLater served with the 11th, 13th and 82nd Airborne Divisions, and in Korea.'],
];

export function renderDedication(text, base = '') {
  text.replaceChildren(...DEDICATION.map(line => {
    const p = document.createElement('p');
    for (const part of line) {
      if (typeof part === 'string') {
        p.append(part);
      } else {
        const a = document.createElement('a');
        a.textContent = part[0];
        a.href = base + part[1];
        p.append(a);
      }
    }
    return p;
  }));
}
