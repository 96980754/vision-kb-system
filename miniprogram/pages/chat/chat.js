const api = require('../../utils/api');

Page({
  data: {
    userEmail: '',
    conversationId: '',
    categories: ['', '表面缺陷检测', '尺寸测量', '定位引导', '读码识别', '3D轮廓/拆垛', '故障排查/知识问答'],
    selectedCategory: '',
    messages: [{ role: 'assistant', content: '您好！请输入检测/测量/定位需求，或直接询问 14 品牌库内具体型号参数。' }],
    historyList: [],
    showHistory: false,
    inputText: '',
    sending: false
  },
  onShow() {
    const app = getApp();
    this.setData({ userEmail: app.globalData.userEmail || '', selectedCategory: app.globalData.selectedCategory || '' });
    if (app.globalData.pendingRequirement) {
      const req = app.globalData.pendingRequirement;
      app.globalData.pendingRequirement = null;
      const summary = `请为以下需求选型：模式=${req.mode}，视野=${req.dimensions_mm || '未填'}mm，最小缺陷=${req.accuracy_mm || '未填'}mm，WD=${req.wd_mm || '未填'}mm，材质=${req.material || '未填'}，k=${req.oversampling_factor}`;
      this.sendMessage(summary, req);
    }
  },
  onGoLogin() { wx.navigateTo({ url: '/pages/login/login' }); },
  onPickCategory(e) {
    const val = e.currentTarget.dataset.val;
    this.setData({ selectedCategory: val });
    getApp().globalData.selectedCategory = val;
  },
  onInput(e) { this.setData({ inputText: e.detail.value }); },
  async onToggleHistory() {
    const next = !this.data.showHistory;
    this.setData({ showHistory: next });
    if (next && getApp().globalData.accessToken) {
      try {
        const res = await api.listConversations();
        this.setData({ historyList: (res.data && res.data.items) || [] });
      } catch (_err) {}
    }
  },
  async onLoadConversation(e) {
    const id = e.currentTarget.dataset.id;
    try {
      const res = await api.getConversationDetail(id);
      const msgs = (res.data && res.data.messages) || [];
      this.setData({ conversationId: id, messages: msgs, showHistory: false });
    } catch (err) {
      wx.showToast({ title: err.message || '加载失败', icon: 'none' });
    }
  },
  onSend() {
    const text = this.data.inputText.trim();
    if (!text) return;
    this.setData({ inputText: '' });
    this.sendMessage(text, null);
  },
  async sendMessage(rawText, structuredParams) {
    if (!getApp().globalData.accessToken) {
      wx.navigateTo({ url: '/pages/login/login' });
      return;
    }
    const cat = this.data.selectedCategory;
    const text = cat ? `【场景分类：${cat}】\n${rawText}` : rawText;
    const nextMsgs = this.data.messages.concat([{ role: 'user', content: text }]);
    this.setData({ messages: nextMsgs, sending: true });
    try {
      const res = await api.sendChat({
        conversation_id: this.data.conversationId || undefined,
        client_type: 'miniprogram',
        message: text,
        structured_params: structuredParams,
        stream: false
      });
      const data = res.data || {};
      const reply = data.reply || data.answer || res.message || '已完成响应';
      this.setData({
        conversationId: data.conversation_id || this.data.conversationId,
        messages: nextMsgs.concat([{ role: 'assistant', content: reply }])
      });
    } catch (err) {
      this.setData({ messages: nextMsgs.concat([{ role: 'assistant', content: `请求失败：${err.message}` }]) });
    } finally {
      this.setData({ sending: false });
    }
  }
});
