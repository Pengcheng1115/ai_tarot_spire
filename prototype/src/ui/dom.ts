// 极简 DOM 工具 + 通用弹窗
import { enhanceImageFadeIn } from './media';

export type Child = Node | string | number | null | undefined | false | Child[];

export function h<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: Record<string, any> = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === 'html') el.innerHTML = v;
    else if (k === 'disabled') (el as any).disabled = !!v;
    else el.setAttribute(k, String(v));
  }
  append(el, children);
  return el;
}

export function append(el: Element, children: Child[]) {
  for (const c of children) {
    if (c == null || c === false) continue;
    if (Array.isArray(c)) append(el, c);
    else if (c instanceof Node) el.appendChild(c);
    else el.appendChild(document.createTextNode(String(c)));
  }
}

export function svg(markup: string, cls = ''): HTMLElement {
  const span = document.createElement('span');
  span.className = `svgwrap ${cls}`;
  span.innerHTML = markup;
  return span;
}

let modalSeq = 0;

export interface ModalOpts {
  dismissable?: boolean;
  onDismiss?: () => void;
}

/** 原生 <dialog> 弹窗：默认支持点击遮罩与 Esc 关闭；必选抉择需传 dismissable: false */
export function modal(
  title: string,
  body: Child,
  actions: { label: string; onClick: () => void; primary?: boolean; disabled?: boolean }[] = [],
  wide = false,
  opts: ModalOpts = {},
) {
  const dismissable = opts.dismissable ?? true;
  const titleId = `dlg-title-${++modalSeq}`;
  const dialog = h('dialog', {
    class: `modal${wide ? ' wide' : ''}`,
    'aria-labelledby': titleId,
    closedby: dismissable ? 'any' : 'none',
  });
  let closedViaCode = false;
  const close = () => {
    closedViaCode = true;
    if (dialog.open) dialog.close();
    else dialog.remove();
  };

  if (!dismissable) {
    dialog.addEventListener('cancel', (e) => e.preventDefault());
  } else if (!('closedBy' in HTMLDialogElement.prototype)) {
    const outside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    dialog.addEventListener('pointerdown', (e) => {
      pressedOutside = outside(e as PointerEvent);
    });
    dialog.addEventListener('pointerup', (e) => {
      if (pressedOutside && outside(e as PointerEvent)) dialog.close();
      pressedOutside = false;
    });
  }

  dialog.addEventListener('close', () => {
    dialog.returnValue = '';
    dialog.remove();
    if (!closedViaCode) opts.onDismiss?.();
  });

  const head = h('h3', { id: titleId, class: 'modal-title' }, title);
  const bodyWrap = h('div', { class: 'modal-body' }, body);
  const foot = actions.length
    ? h('div', { class: 'modal-actions' }, actions.map((a) =>
        h('button', { type: 'button', class: `btn${a.primary ? ' primary' : ''}`, disabled: a.disabled, onclick: () => a.onClick() }, a.label)))
    : null;
  append(dialog, [head, bodyWrap, foot]);
  document.body.appendChild(dialog);
  enhanceImageFadeIn(dialog);
  dialog.showModal();
  return close;
}

/** 通用多选：从若干元素里选 min～max 个 */
export function pickMany<T>(
  title: string,
  items: { key: T; el: HTMLElement }[],
  min: number,
  max: number,
  opts: { confirmLabel?: string; cancelable?: boolean; hint?: string } = {},
): Promise<T[] | null> {
  return new Promise((resolve) => {
    const chosen = new Set<T>();
    const grid = h('div', { class: 'pick-grid' });
    const counter = h('div', { class: 'pick-hint' });
    let confirmBtn: HTMLButtonElement;
    const refresh = () => {
      const scrollNote = items.length > 6 ? ' · 可上下滚动查看全部' : '';
      counter.textContent = `${opts.hint ? opts.hint + ' · ' : ''}已选 ${chosen.size} / ${max === min ? min : `${min}～${max}`}${scrollNote}`;
      confirmBtn.disabled = chosen.size < min || chosen.size > max;
    };
    for (const it of items) {
      const wrap = h('div', { class: 'pick-item' }, it.el);
      wrap.addEventListener('click', () => {
        if (chosen.has(it.key)) chosen.delete(it.key);
        else {
          if (max === 1) {
            chosen.clear();
            grid.querySelectorAll('.pick-item.sel').forEach((x) => x.classList.remove('sel'));
          }
          if (chosen.size >= max) return;
          chosen.add(it.key);
        }
        wrap.classList.toggle('sel', chosen.has(it.key));
        refresh();
      });
      grid.appendChild(wrap);
    }
    const actions: { label: string; onClick: () => void; primary?: boolean }[] = [];
    if (opts.cancelable) actions.push({ label: '取消', onClick: () => { close(); resolve(null); } });
    actions.push({ label: opts.confirmLabel ?? '确定', primary: true, onClick: () => { close(); resolve([...chosen]); } });
    const close = modal(
      title,
      h('div', {}, counter, grid),
      actions,
      items.length > 3,
      { dismissable: !!opts.cancelable, onDismiss: () => resolve(null) },
    );
    const allDialogs = document.querySelectorAll('dialog.modal');
    confirmBtn = allDialogs[allDialogs.length - 1].querySelector('.modal-actions .btn.primary') as HTMLButtonElement;
    refresh();
  });
}

export function toast(msg: string) {
  const t = h('div', { class: 'toast' }, msg);
  document.body.appendChild(t);
  setTimeout(() => t.classList.add('out'), 1600);
  setTimeout(() => t.remove(), 2200);
}
