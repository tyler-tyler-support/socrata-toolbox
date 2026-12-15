const path = require('path');
const HtmlWebpackPlugin = require('html-webpack-plugin');

// Local portal bundle. Written to dist/, served by the Flask app (portal/app.py).
module.exports = {
  entry: { app: './src/portal/index.tsx' },
  output: { path: path.resolve(__dirname, 'dist'), filename: '[name].js', clean: true },
  module: {
    rules: [
      { test: /\.tsx?$/, use: 'ts-loader', exclude: [/node_modules/, /\.test\.tsx?$/, /setupTests\.ts$/] },
      { test: /\.css$/, use: ['style-loader', 'css-loader', 'postcss-loader'] },
    ],
  },
  resolve: {
    extensions: ['.tsx', '.ts', '.js'],
    alias: {
      '@': path.resolve(__dirname, 'src'),
      '@shared': path.resolve(__dirname, 'src/shared'),
      '@popup': path.resolve(__dirname, 'src/popup'),
      '@portal': path.resolve(__dirname, 'src/portal'),
    },
  },
  plugins: [new HtmlWebpackPlugin({ template: './src/portal/index.html', filename: 'index.html', chunks: ['app'] })],
  devtool: 'cheap-module-source-map',
};
