const api = require('../../utils/api');

Page({
  data: {
    categories: ['', '表面缺陷检测', '尺寸测量', '定位引导', '读码识别', '3D轮廓/拆垛', '多工位复合方案'],
    activeCategory: '',
    keyword: '',
    items: [],
    activeDetail: null
  },
  onShow() {
    if (getApp().globalData.accessToken) {
      this.loadList();
    }
  },
  onSelectCategory(e) {
    this.setData({ activeCategory: e.currentTarget.dataset.val, activeDetail: null });
    this.loadList();
  },
  onKeyword(e) { this.setData({ keyword: e.detail.value }); },
  async loadList() {
    try {
      const res = await api.listSolutions(this.data.activeCategory, this.data.keyword.trim());
      this.setData({ items: (res.data && res.data.items) || [] });
    } catch (_err) {}
  },
  async onOpenDetail(e) {
    const id = e.currentTarget.dataset.id;
    try {
      const res = await api.getSolutionDetail(id);
      this.setData({ activeDetail: res.data });
    } catch (err) {
      wx.showToast({ title: err.message || '加载方案失败', icon: 'none' });
    }
  },
  onCloseDetail() { this.setData({ activeDetail: null }); }
});
