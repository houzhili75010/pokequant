// JSON Lines protocol. A single target in doubles loses only the spread modifier.
const calc = require(process.argv[2]+'/adaptable');
const gen = require(process.argv[2]+'/data').Generations.get(0);
const {calculateChampions} = require(process.argv[2]+'/mechanics/champions');
const {getFinalSpeed} = require(process.argv[2]+'/mechanics/util');
const id = s => s.toLowerCase().replace(/[^a-z0-9]/g,'');
const keys = ['hp','atk','def','spa','spd','spe'];
function pokemon(p) {
  if (!gen.species.get(id(p.species)) || !gen.natures.get(id(p.nature))) throw Error(JSON.stringify(p));
  const evs = Object.fromEntries(keys.map((k,i)=>[k,p.sp[i]]));
  if (p.ability && !gen.abilities.get(id(p.ability))) throw Error(p.ability);
  if (p.item && !gen.items.get(id(p.item))) throw Error(p.item);
  const mon = new calc.Pokemon(gen, p.species, {evs, nature:p.nature, ability:p.ability,
    item:p.item, abilityOn:p.abilityOn, boosts:p.boosts, curHP:p.curHP, status:p.status});
  if (p.curHP!==undefined && (p.curHP!==mon.curHP() || p.curHP<1)) throw Error('Invalid HP');
  return mon;
}
function run(q) {
  const a = pokemon(q.a);
  const field = new calc.Field({gameType:'Doubles', ...q.field});
  if (!q.d && q.move) {
    const m = gen.moves.get(id(q.move));
    if (!m) throw Error(q.move);
    return {category:m.category, spread:['allAdjacent','allAdjacentFoes'].includes(m.target)};
  }
  if (!q.d) return {gen:gen.num, base:a.species.baseStats, stats:a.rawStats, ability:a.ability,
    speed:getFinalSpeed(gen,a,field,field.attackerSide)};
  const d = pokemon(q.d);
  const data = gen.moves.get(id(q.move));
  if(!data || data.category==='Status') throw Error('Invalid damaging move '+q.move);
  const spread = ['allAdjacent','allAdjacentFoes'].includes(data.target);
  if(q.targets===2 && !spread) throw Error('Not spread: '+q.move);
  const m = new calc.Move(gen,q.move,{ability:a.ability,item:a.item,
    overrides:spread && q.targets===1 ? {target:'normal'} : {}});
  const r = calculateChampions(gen,a.clone(),d.clone(),m.clone(),field.clone());
  const rolls = typeof r.damage==='number' ? Array(16).fill(r.damage) : r.damage;
  if (rolls.length!==16 || !rolls.every(Number.isInteger)) throw Error('Unsupported damage distribution');
  return {rolls, hp:d.curHP(), maxhp:d.maxHP(), atk:a.rawStats, def:d.rawStats, type:r.move.type,
    power:r.rawDesc.moveBP ?? r.move.bp, category:m.category, modifiers:r.rawDesc};
}
require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
  try { console.log(JSON.stringify(run(JSON.parse(line)))); }
  catch (e) { console.log(JSON.stringify({error:e.stack})); }
});
