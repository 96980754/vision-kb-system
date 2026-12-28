App({
  globalData: {
    // 生产上线替换为客户已备案 HTTPS 域名（搭配 deploy/nginx-vision-kb.conf 同域反代）
    apiBase: 'http://localhost:8000',
    authBase: 'http://localhost:3080',
    accessToken: '',
    userEmail: '',
    userRole: 'USER',
    pendingRequirement: null,
    selectedCategory: ''
  },
  onLaunch() {
    const token = wx.getStorageSync('vision_access_token') || '';
    const email = wx.getStorageSync('vision_user_email') || '';
    const role = wx.getStorageSync('vision_user_role') || 'USER';
    this.globalData.accessToken = token;
    this.globalData.userEmail = email;
    this.globalData.userRole = role;
  },
  setSession(token, email, role) {
    this.globalData.accessToken = token || '';
    this.globalData.userEmail = email || '';
    this.globalData.userRole = role || 'USER';
    wx.setStorageSync('vision_access_token', this.globalData.accessToken);
    wx.setStorageSync('vision_user_email', this.globalData.userEmail);
    wx.setStorageSync('vision_user_role', this.globalData.userRole);
  },
  clearSession() {
    this.setSession('', '', 'USER');
  }
});
