(() => {
  'use strict';
  const id = document.body.dataset.student, key = 'poe-2027-' + id;
  const $ = s => document.querySelector(s);
  const dates = window.POE_SESSIONS;
  const states = ['To do', 'Building', 'Blocked', 'Done'];
  const status = $('#save-status');
  let data = {}, filter = 'Open', current = '';
  const safe = obj => {
    if (obj?.project !== id || obj.version !== 1 || !obj.entries || typeof obj.entries !== 'object') throw Error();
    const rows = {};
    dates.forEach(({date}) => {
      const e = obj.entries[date];
      if (!e) return;
      if (!states.includes(e.state) || typeof e.note !== 'string' || e.note.length > 2000) throw Error();
      rows[date] = {state:e.state, note:e.note};
    });
    return rows;
  };
  const payload = () => JSON.stringify({project:id, version:1, entries:data}, null, 2);
  const save = () => {
    try { localStorage.setItem(key, payload()); status.textContent = 'Saved on this browser'; }
    catch { status.textContent = 'Storage unavailable. Download a backup before leaving.'; }
  };
  try { const str = localStorage.getItem(key); if (str) data = safe(JSON.parse(str)); }
  catch { status.textContent = 'Could not load local data. Import a backup if needed.'; }
  const state = d => data[d]?.state || states[0];
  const label = d => new Date(d + 'T12:00:00').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric'});
  function refresh() {
    const done = dates.filter(s=>state(s.date)==='Done').length;
    $('#progress').value = done;
    $('#tally').textContent = done + ' / ' + dates.length + ' complete';
    const next = dates.find(s=>state(s.date)!=='Done');
    $('#upcoming').textContent = next ? label(next.date) + '  ·  ' + state(next.date) : 'All build periods complete';
    $('#brief').textContent = next ? next[id] : 'Save your final backup, test log and build photos.';
    current = next?.date;
    $('#sessions').querySelectorAll('details').forEach(el => {
      const s = state(el.id);
      el.dataset.stage = s;
      el.querySelector('.badge').textContent = s;
      el.hidden = filter === 'Open' ? s === 'Done' : filter !== 'All' && filter !== s;
    });
    $('#empty').hidden = !!$('#sessions details:not([hidden])');
  }
  function render() {
    $('#sessions').replaceChildren();
    dates.forEach(({date,start,end,[id]:task}, i) => {
      const row = document.createElement('details');
      row.id = date;
      row.innerHTML = '<summary><b></b><span class="task"></span><span class="badge"></span></summary><div class="entry"><label>Stage<select></select></label><label>Evidence and next step<textarea maxlength="2000" rows="3" placeholder="Record a measurement, the file name of your evidence and what you will try next."></textarea></label></div>';
      row.querySelector('b').textContent = label(date);
      row.querySelector('.task').textContent = task;
      const select = row.querySelector('select'), note = row.querySelector('textarea');
      states.forEach(s=>select.add(new Option(s, s)));
      select.value = state(date);
      note.value = data[date]?.note || '';
      const update = () => {data[date] = {state:select.value,note:note.value};save();};
      select.onchange = () => {update();refresh();};
      note.oninput = update;
      $('#sessions').append(row);
    });
    refresh();
  }
  $('#filter').onchange = e => {filter=e.target.value;refresh();};
  $('#jump').onclick = () => {
    $('#filter').value = filter = current ? 'Open':'All'; refresh();
    const entry = document.getElementById(current || dates.at(-1).date);
    entry.open = true; entry.scrollIntoView({block:'center'}); entry.querySelector('summary').focus({preventScroll:true});
  };
  $('#backup').onclick = () => {
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([payload()], {type:'application/json'}));
    a.download=id+'-poe-'+new Date().toISOString().slice(0,10)+'.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  $('#restore').onchange = async e => {
    const file=e.target.files[0]; if(!file) return;
    try {
      if(file.size>300000) throw Error();
      const entries=safe(JSON.parse(await file.text()));
      if(!Object.keys(data).length || confirm('Replace this project’s current notes and stages with the selected backup?')){
        data=entries;save();render();
      }
    } catch {status.textContent='That file is not a valid backup for this project. Nothing changed.';}
    e.target.value='';
  };
  render();
  const reveal = () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches('details')) target.open = true;
  };
  reveal(); window.addEventListener('hashchange', reveal);
})();
