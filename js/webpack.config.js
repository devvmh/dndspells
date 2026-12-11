var path = require("path")
var webpack = require('webpack')
var BundleTracker = require('webpack-bundle-tracker')

// `webpack --env e2e` builds into e2e-results/ for the end-to-end tests,
// leaving the deployed bundle and webpack-stats.json alone.
module.exports = (env = {}) => ({
  context: __dirname,

  entry: './src/index.jsx', // entry point of our app. assets/js/index.js should require other js modules and dependencies it needs

  output: {
      path: path.resolve(env.e2e ? './e2e-results/lib/' : './lib/'),
      filename: "[name]-[contenthash].js",
  },

  plugins: [
    new BundleTracker({
      filename: env.e2e ? './e2e-results/webpack-stats.json' : './webpack-stats.json',
      publicPath: '/static/'
    }),
  ],

  module: {
    rules: [
      { test: /\.jsx?$/, exclude: /node_modules/, loader: 'babel-loader'},
    ],
  },

  resolve: {
    modules: ['node_modules'],
    extensions: ['.js', '.jsx']
  },
})
