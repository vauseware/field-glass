// Immersive journeys exercise the earlier player. Keep the battle's own skin.
module.exports = async base => {
  const { classicThemeFor } = await import('../../../../themes.js');
  const battles = await (await fetch(base+'battles/index.json')).json();
  return hash => {
    const battle = battles.find(b => b.id === hash.split(/[@,]/)[0]);
    return `${base}?theme=${classicThemeFor(battle).id}#${hash}`;
  };
};
