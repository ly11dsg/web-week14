const themeButton = document.querySelector('#theme-button');
const menuButton = document.querySelector('#menu-button');
const navigation = document.querySelector('#site-nav');

function setTheme(theme) {
  const dark = theme === 'dark';
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  themeButton.setAttribute('aria-pressed', String(dark));
  themeButton.textContent = dark ? '浅色模式' : '深色模式';
}

setTheme(localStorage.getItem('week14-theme'));
themeButton.addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('week14-theme', theme);
  setTheme(theme);
});

function setMenu(open) {
  navigation.classList.toggle('open', open);
  menuButton.setAttribute('aria-expanded', String(open));
}

menuButton.addEventListener('click', () => setMenu(!navigation.classList.contains('open')));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && navigation.classList.contains('open')) {
    setMenu(false);
    menuButton.focus();
  }
});

const greeting = document.querySelector('#greeting');
if (greeting) {
  const greetings = [
    '你好，欢迎来看看我的网页！',
    '今天过得怎么样？欢迎来留言。',
    '很高兴认识你，祝你今天顺利！',
  ];
  let greetingIndex = 0;
  document.querySelector('#change-greeting').addEventListener('click', () => {
    greetingIndex = (greetingIndex + 1) % greetings.length;
    greeting.textContent = greetings[greetingIndex];
  });

  const counter = document.querySelector('#click-count');
  let clicks = Number(localStorage.getItem('week14-clicks')) || 0;
  counter.textContent = clicks;
  document.querySelector('#count-button').addEventListener('click', () => {
    clicks += 1;
    counter.textContent = clicks;
    localStorage.setItem('week14-clicks', String(clicks));
  });
}
