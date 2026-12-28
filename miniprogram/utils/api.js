function rawRequest(baseUrl, path, method = 'GET', data = null, requireAuth = true) {
  const app = getApp();
  const base = (baseUrl || '').replace(/\/$/, '');
  const headers = {
    'Content-Type': 'application/json',
    'X-Client-Type': 'miniprogram'
  };
  if (app.globalData.accessToken) {
    headers.Authorization = 'Bearer ' + app.globalData.accessToken;
  }
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${base}${path}`,
      method,
      data,
      header: headers,
      success(res) {
        if (res.statusCode === 401 && requireAuth) {
          app.clearSession();
          wx.navigateTo({ url: '/pages/login/login' });
          reject(new Error('登录已失效，请重新登录'));
          return;
        }
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          const detail = (res.data && (res.data.message || res.data.detail)) || `HTTP ${res.statusCode}`;
          reject(new Error(detail));
        }
      },
      fail(err) {
        reject(new Error(err.errMsg || '网络请求失败'));
      }
    });
  });
}

function apiRequest(path, method = 'GET', data = null, requireAuth = true) {
  return rawRequest(getApp().globalData.apiBase, path, method, data, requireAuth);
}

module.exports = {
  login: (email, password) =>
    rawRequest(getApp().globalData.authBase, '/api/auth/login', 'POST', { email, password }, false),
  getSchema: () => apiRequest('/api/v1/vision/schema', 'GET', null, false),
  evaluateFeasibility: (requirement) =>
    apiRequest('/api/v1/vision/evaluate-feasibility', 'POST', requirement, false),
  validateAndCalc: (formulaId, params) =>
    apiRequest('/api/v1/vision/validate-and-calc', 'POST', { formula_id: formulaId, params }, false),
  sendChat: (payload) => apiRequest('/api/v1/vision/chat', 'POST', payload, true),
  listConversations: () => apiRequest('/api/v1/vision/conversations', 'GET', null, true),
  getConversationDetail: (id) => apiRequest(`/api/v1/vision/conversations/${encodeURIComponent(id)}`, 'GET', null, true),
  listSolutions: (category = '', keyword = '') =>
    apiRequest(
      `/api/v1/vision/solutions?category=${encodeURIComponent(category)}&keyword=${encodeURIComponent(keyword)}`,
      'GET',
      null,
      true
    ),
  getSolutionDetail: (id) => apiRequest(`/api/v1/vision/solutions/${id}`, 'GET', null, true)
};
