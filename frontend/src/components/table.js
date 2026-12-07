import { TabulatorFull as Tabulator } from 'tabulator-tables';
import 'tabulator-tables/dist/css/tabulator.min.css';

export class Table {
  constructor(container, options = {}) {
    this.container = typeof container === 'string' ? document.querySelector(container) : container;
    this.columns = options.columns || [];
    this.data = options.data || [];
    this.options = { pagination: options.pagination !== false, paginationSize: options.paginationSize || 20,
      sortable: options.sortable !== false, filterable: options.filterable !== false,
      selectable: options.selectable || false, ...options };
    this.tabulator = null;
    this.destroyed = false;
    this.init();
  }

  init() {
    if (!this.container || this.destroyed) return;
    this.tabulator = new Tabulator(this.container, {
      data: this.data, columns: this.columns,
      pagination: this.options.pagination, paginationSize: this.options.paginationSize,
      sortable: this.options.sortable, selectableRows: this.options.selectable,
      layout: 'fitColumns', responsiveLayout: 'collapse', height: this.options.height || '100%',
      locale: 'fr', langs: { fr: { pagination: {
        page_size: 'Lignes par page', page_title: 'Afficher page', first: 'Première',
        first_title: 'Première page', last: 'Dernière', last_title: 'Dernière page',
        prev: 'Précédente', prev_title: 'Page précédente', next: 'Suivante',
        next_title: 'Page suivante', all: 'Tout',
      } } },
    });
    this.attachEvents();
  }

  attachEvents() {
    if (this.options.onRowClick) this.tabulator.on('rowClick', (event, row) => this.options.onRowClick(event, row));
    if (this.options.onRowSelection) this.tabulator.on('rowSelectionChanged', (data, rows) => this.options.onRowSelection(data, rows));
    if (this.options.onDataLoaded) this.tabulator.on('dataLoaded', (data) => this.options.onDataLoaded(data));
  }
  setData(data) { this.data = data; return this.tabulator?.setData(data); }
  getData() { return this.tabulator?.getData() || []; }
  getSelectedData() { return this.tabulator?.getSelectedData() || []; }
  getSelectedRows() { return this.tabulator?.getSelectedRows() || []; }
  clearFilter() { return this.tabulator?.clearFilter(); }
  setFilter(field, type, value) { return this.tabulator?.setFilter(field, type, value); }
  addFilter(field, type, value) { return this.tabulator?.addFilter(field, type, value); }
  redraw() { return this.tabulator?.redraw(); }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.tabulator?.destroy();
    this.tabulator = null;
  }
}
