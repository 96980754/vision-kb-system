const api = require('../../utils/api');

Page({
  data: { email: '', password: '', loading: false, errorMsg: '' },
  onEmail(e) { this.setData({ email: e.detail.value, errorMsg: '' }); },
  onPassword(e) { this.setData({ password: e.detail.value, errorMsg: '' }); },
  async onSubmit() {
    const email = this.data.email.trim();
    const password = this.data.password;
    if (!email || !password) {
      this.setData({ errorMsg: '请输入邮箱和密码' });
      return;
    }
    this.setData({ loading: true, errorMsg: '' });
    try {
      const res = await api.login(email, password);
      const token = res.token || '';
      const role = (res.user && res.user.role) || 'USER';
      if (!token) throw new Error('登录未返回有效凭证');
      getApp().setSession(token, email, role);
      wx.showToast({ title: '登录成功', icon: 'success' });
      wx.switchTab({ url: '/pages/chat/chat' });
    } catch (err) {
      this.setData({ errorMsg: err.message || '登录失败，请检查账号密码' });
    } finally {
      this.setData({ loading: false });
    }
  }
});
