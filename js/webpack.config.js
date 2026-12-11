const path = require('path');
const BundleTracker = require('webpack-bundle-tracker');

// `webpack --env e2e` builds into e2e-results/ for the end-to-end tests,
// leaving the deployed bundle and webpack-stats.json alone.
module.exports = (env = {}) => ({
  mode: 'production',
  context: __dirname,

  entry: './src/index.jsx', // entry point of our app. assets/js/index.js should require other js modules and dependencies it needs

  output: {
    path: path.resolve(__dirname, env.e2e ? 'e2e-results/lib' : 'lib'),
    filename: '[name]-[contenthash].js',
    publicPath: '/static/',
  },

  plugins: [
    new BundleTracker({
      path: env.e2e ? path.resolve(__dirname, 'e2e-results') : __dirname,
      filename: 'webpack-stats.json',
    }),
  ],

  module: {
    rules: [
      { test: /\.jsx?$/, exclude: /node_modules/, loader: 'babel-loader' },
    ],
  },

  resolve: {
    modules: ['node_modules'],
    extensions: ['.js', '.jsx'],
  },
});
