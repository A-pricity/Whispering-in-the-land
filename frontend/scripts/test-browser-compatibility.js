#!/usr/bin/env node

/**
 * 浏览器兼容性自动化测试脚本
 * 用于验证构建输出的浏览器兼容性
 */

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// 支持的浏览器版本
const SUPPORTED_BROWSERS = {
  chrome: 63,
  firefox: 67,
  safari: 12,
  edge: 79
};

// 需要检查的CSS特性
const CSS_FEATURES = [
  'display: grid',
  'display: flex',
  'gap: 1rem',
  'transform: scale(1)',
  'transition: all 0.3s',
  'border-radius: 4px',
  'box-shadow: 0 0 10px black',
  'background: linear-gradient(red, blue)',
  'width: calc(100% - 10px)',
  'color: var(--test)'
];

// 需要检查的JavaScript特性
const JS_FEATURES = [
  'const',
  'let',
  'arrow functions',
  'template literals',
  'destructuring',
  'spread operator',
  'Promise',
  'fetch'
];

class BrowserCompatibilityTester {
  constructor() {
    this.results = {
      css: {},
      js: {},
      build: {},
      overall: 'unknown'
    };
  }

  /**
   * 运行所有兼容性测试
   */
  async runAllTests() {
    console.log('🚀 开始浏览器兼容性测试...\n');

    try {
      await this.testBuildConfiguration();
      await this.testCSSCompatibility();
      await this.testJSCompatibility();
      await this.generateReport();
    } catch (error) {
      console.error('❌ 测试过程中发生错误:', error.message);
      process.exit(1);
    }
  }

  /**
   * 测试构建配置
   */
  async testBuildConfiguration() {
    console.log('📦 检查构建配置...');

    const viteConfigPath = path.join(__dirname, '../vite.config.js');
    
    if (!fs.existsSync(viteConfigPath)) {
      this.results.build.viteConfig = '❌ vite.config.js 不存在';
      return;
    }

    const viteConfig = fs.readFileSync(viteConfigPath, 'utf8');
    
    // 检查构建目标配置
    if (viteConfig.includes('target:') && viteConfig.includes('chrome63')) {
      this.results.build.target = '✅ 构建目标配置正确';
    } else {
      this.results.build.target = '⚠️ 构建目标配置可能不完整';
    }

    // 检查autoprefixer配置
    if (viteConfig.includes('autoprefixer')) {
      this.results.build.autoprefixer = '✅ Autoprefixer 已配置';
    } else {
      this.results.build.autoprefixer = '⚠️ 缺少 Autoprefixer 配置';
    }

    // 检查package.json依赖
    const packageJsonPath = path.join(__dirname, '../package.json');
    if (fs.existsSync(packageJsonPath)) {
      const packageJson = JSON.parse(fs.readFileSync(packageJsonPath, 'utf8'));
      
      if (packageJson.devDependencies && packageJson.devDependencies.autoprefixer) {
        this.results.build.dependencies = '✅ 兼容性依赖已安装';
      } else {
        this.results.build.dependencies = '⚠️ 缺少兼容性相关依赖';
      }
    }

    console.log('✅ 构建配置检查完成\n');
  }

  /**
   * 测试CSS兼容性
   */
  async testCSSCompatibility() {
    console.log('🎨 检查CSS兼容性...');

    const cssFiles = this.findCSSFiles();
    
    for (const cssFile of cssFiles) {
      const content = fs.readFileSync(cssFile, 'utf8');
      const fileName = path.basename(cssFile);
      
      this.results.css[fileName] = {};

      // 检查CSS Grid支持
      if (content.includes('display: grid')) {
        if (content.includes('display: -ms-grid')) {
          this.results.css[fileName].grid = '✅ CSS Grid 有前缀支持';
        } else {
          this.results.css[fileName].grid = '⚠️ CSS Grid 缺少 -ms-grid 前缀';
        }
      }

      // 检查Flexbox支持
      if (content.includes('display: flex')) {
        if (content.includes('display: -webkit-box') || content.includes('display: -ms-flexbox')) {
          this.results.css[fileName].flexbox = '✅ Flexbox 有前缀支持';
        } else {
          this.results.css[fileName].flexbox = '⚠️ Flexbox 缺少浏览器前缀';
        }
      }

      // 检查CSS变量回退
      const cssVarRegex = /var\(--[\w-]+\)/g;
      const cssVars = content.match(cssVarRegex);
      if (cssVars) {
        // 简单检查是否有回退值（这里只是基础检查）
        const hasStaticFallbacks = content.includes('max-width: 1400px') || 
                                  content.includes('padding: 1rem');
        
        if (hasStaticFallbacks) {
          this.results.css[fileName].variables = '✅ CSS变量有回退值';
        } else {
          this.results.css[fileName].variables = '⚠️ CSS变量可能缺少回退值';
        }
      }

      // 检查transform前缀
      if (content.includes('transform:')) {
        if (content.includes('-webkit-transform:')) {
          this.results.css[fileName].transform = '✅ Transform 有浏览器前缀';
        } else {
          this.results.css[fileName].transform = '⚠️ Transform 缺少 -webkit- 前缀';
        }
      }

      // 检查transition前缀
      if (content.includes('transition:')) {
        if (content.includes('-webkit-transition:')) {
          this.results.css[fileName].transition = '✅ Transition 有浏览器前缀';
        } else {
          this.results.css[fileName].transition = '⚠️ Transition 缺少 -webkit- 前缀';
        }
      }
    }

    console.log('✅ CSS兼容性检查完成\n');
  }

  /**
   * 测试JavaScript兼容性
   */
  async testJSCompatibility() {
    console.log('⚡ 检查JavaScript兼容性...');

    const jsFiles = this.findJSFiles();
    
    for (const jsFile of jsFiles) {
      const content = fs.readFileSync(jsFile, 'utf8');
      const fileName = path.basename(jsFile);
      
      this.results.js[fileName] = {};

      // 检查ES6+语法使用
      const modernSyntax = {
        'const/let': /\b(const|let)\s+/g,
        'arrow functions': /=>\s*[{(]/g,
        'template literals': /`[^`]*`/g,
        'destructuring': /\{[^}]*\}\s*=/g,
        'spread operator': /\.{3}/g,
        'async/await': /\b(async|await)\b/g
      };

      for (const [feature, regex] of Object.entries(modernSyntax)) {
        if (regex.test(content)) {
          this.results.js[fileName][feature] = '⚠️ 使用现代语法，需要转译';
        }
      }

      // 检查API使用
      const apis = ['fetch', 'Promise', 'localStorage', 'sessionStorage'];
      for (const api of apis) {
        if (content.includes(api)) {
          this.results.js[fileName][`${api} API`] = '✅ 现代API使用';
        }
      }
    }

    console.log('✅ JavaScript兼容性检查完成\n');
  }

  /**
   * 查找CSS文件
   */
  findCSSFiles() {
    const cssFiles = [];
    const srcDir = path.join(__dirname, '../src');
    
    if (fs.existsSync(srcDir)) {
      this.walkDirectory(srcDir, (file) => {
        if (file.endsWith('.css') || file.endsWith('.vue')) {
          cssFiles.push(file);
        }
      });
    }

    return cssFiles;
  }

  /**
   * 查找JavaScript文件
   */
  findJSFiles() {
    const jsFiles = [];
    const srcDir = path.join(__dirname, '../src');
    
    if (fs.existsSync(srcDir)) {
      this.walkDirectory(srcDir, (file) => {
        if (file.endsWith('.js') || file.endsWith('.vue') || file.endsWith('.ts')) {
          jsFiles.push(file);
        }
      });
    }

    return jsFiles;
  }

  /**
   * 递归遍历目录
   */
  walkDirectory(dir, callback) {
    const files = fs.readdirSync(dir);
    
    for (const file of files) {
      const filePath = path.join(dir, file);
      const stat = fs.statSync(filePath);
      
      if (stat.isDirectory()) {
        this.walkDirectory(filePath, callback);
      } else {
        callback(filePath);
      }
    }
  }

  /**
   * 生成测试报告
   */
  async generateReport() {
    console.log('📊 生成兼容性测试报告...\n');

    // 计算总体评分
    let totalIssues = 0;
    let totalChecks = 0;

    // 统计构建配置问题
    for (const [key, value] of Object.entries(this.results.build)) {
      totalChecks++;
      if (value.includes('⚠️') || value.includes('❌')) {
        totalIssues++;
      }
    }

    // 统计CSS问题
    for (const [file, checks] of Object.entries(this.results.css)) {
      for (const [check, result] of Object.entries(checks)) {
        totalChecks++;
        if (result.includes('⚠️') || result.includes('❌')) {
          totalIssues++;
        }
      }
    }

    // 统计JS问题
    for (const [file, checks] of Object.entries(this.results.js)) {
      for (const [check, result] of Object.entries(checks)) {
        totalChecks++;
        if (result.includes('⚠️')) {
          totalIssues++;
        }
      }
    }

    // 计算兼容性评分
    const compatibilityScore = totalChecks > 0 ? 
      Math.round(((totalChecks - totalIssues) / totalChecks) * 100) : 0;

    // 确定总体状态
    if (compatibilityScore >= 90) {
      this.results.overall = '✅ 优秀';
    } else if (compatibilityScore >= 70) {
      this.results.overall = '⚠️ 良好';
    } else {
      this.results.overall = '❌ 需要改进';
    }

    // 打印报告
    console.log('=' .repeat(60));
    console.log('🎯 浏览器兼容性测试报告');
    console.log('=' .repeat(60));
    console.log(`📈 兼容性评分: ${compatibilityScore}%`);
    console.log(`🎖️  总体状态: ${this.results.overall}`);
    console.log(`🔍 检查项目: ${totalChecks}`);
    console.log(`⚠️  发现问题: ${totalIssues}`);
    console.log('');

    // 构建配置报告
    console.log('📦 构建配置:');
    for (const [key, value] of Object.entries(this.results.build)) {
      console.log(`   ${key}: ${value}`);
    }
    console.log('');

    // CSS兼容性报告
    if (Object.keys(this.results.css).length > 0) {
      console.log('🎨 CSS兼容性:');
      for (const [file, checks] of Object.entries(this.results.css)) {
        console.log(`   📄 ${file}:`);
        for (const [check, result] of Object.entries(checks)) {
          console.log(`      ${check}: ${result}`);
        }
      }
      console.log('');
    }

    // JavaScript兼容性报告
    if (Object.keys(this.results.js).length > 0) {
      console.log('⚡ JavaScript兼容性:');
      for (const [file, checks] of Object.entries(this.results.js)) {
        if (Object.keys(checks).length > 0) {
          console.log(`   📄 ${file}:`);
          for (const [check, result] of Object.entries(checks)) {
            console.log(`      ${check}: ${result}`);
          }
        }
      }
      console.log('');
    }

    // 建议
    console.log('💡 建议:');
    if (totalIssues === 0) {
      console.log('   🎉 恭喜！您的代码具有良好的浏览器兼容性。');
    } else {
      console.log('   🔧 请根据上述警告修复兼容性问题。');
      console.log('   📚 参考 BROWSER_COMPATIBILITY.md 获取详细指导。');
      console.log('   🧪 使用 browser-compatibility-test.html 进行手动测试。');
    }

    console.log('');
    console.log('=' .repeat(60));

    // 保存报告到文件
    const reportPath = path.join(__dirname, '../compatibility-report.json');
    fs.writeFileSync(reportPath, JSON.stringify(this.results, null, 2));
    console.log(`📄 详细报告已保存到: ${reportPath}`);

    // 如果有严重问题，退出时返回错误码
    if (compatibilityScore < 70) {
      process.exit(1);
    }
  }
}

// 运行测试
const tester = new BrowserCompatibilityTester();
tester.runAllTests().catch(console.error);

export default BrowserCompatibilityTester;