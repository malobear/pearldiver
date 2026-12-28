<p align="center"><img src="brand/logo.svg" alt="Pearldiverのロゴ：吹き出しの形をした真珠" width="112"></p>

# Pearldiver：FF14のチャット履歴を検索して読み返せるツール

[English](README.md) · **日本語** · [Deutsch](README.de.md) · [Français](README.fr.md)

**Pearldiverは、ファイナルファンタジーXIV（FF14／FFXIV）のチャットログを読むための、無料のオープンソースツールです。**
Dalamudプラグインの[Chat 2](https://github.com/Infiziert90/ChatTwo)（ChatTwo）と
[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger)が保存した履歴を、ブラウザで夜ごとに読み返したり、
検索したりできます。ゲームを閉じていても使えます。リンクシェル、Tell、フリーカンパニー、パーティ、Say、エモートに対応しています。
データはすべて自分のパソコンの中だけで扱われます。

「あの家は何番地だっけ」「集合は何時だっけ」「あの曲は何だっけ」という、翌朝のためのツールです。

**[ダウンロード](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** · [使い方](#使い方) · [検索のコツ](#検索のコツ) · [プライバシー](#プライバシー)

![昨夜のクロスワールドリンクシェルのチャットを日本語表示で読んでいる画面。左側に夜とチャンネルの一覧がある](docs/screenshots/last-night.ja.png)

## できること

- **会話の流れのまま読めます。** チャットは正午から翌日の正午までを「一晩」としてまとめるので、日付が変わっても途切れません。
- **すべての夜をまとめて検索できます。** 結果をクリックすると、前後の会話ごと表示されます。
- **ゲームを閉じていても使えます。** プラグインが保存した履歴を読みます。
- **Chat 2とMessengerの両方に対応しています。** 両方が保存した同じTellは、一度だけ表示します。
- **プレイ中は自動で更新されます。** 新しいメッセージは数秒で表示されます。
- **見たいチャンネルだけを選べます。** リンクシェルには好きな名前を付けられます。
- **日本語、英語、ドイツ語、フランス語で表示できます。** 最初はブラウザの言語に合わせ、左上のメニューで変更できます。チャットの内容は翻訳されません。

## 使い方

Python 3.9以降と、履歴を保存するプラグインが少なくとも1つ必要です。

- **[Chat 2](https://github.com/Infiziert90/ChatTwo)**：すべてのチャンネルを保存します。まずはこちらがおすすめです。
- **[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger)**：Tellと、Messengerのタブで開いたチャンネルを保存します。

1. **[Pearldiverをダウンロード](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)**して、好きな場所に展開します。
2. **起動します。**
   - **Windows：** [Python](https://www.python.org/downloads/)が入っていなければインストールし、`pearldiver.py`をダブルクリックします。
   - **Mac：** ターミナルでフォルダを開き、`python3 pearldiver.py`を実行します。開発者ツールのインストールを求められたら、許可してください。
   - **Linux：** フォルダの中で`python3 pearldiver.py`を実行します。
3. ブラウザで`http://localhost:4714`が開きます。

`python3 pearldiver.py --demo`で、架空のチャットを使って試すこともできます。ゲームは必要ありません。

## 検索のコツ

| 入力 | 見つかるもの |
|---|---|
| `cherry tree` | 両方の言葉を含むメッセージ（順番は問いません） |
| `"cherry tree"` | この並びのままの言葉 |
| `from:tilly` | Tillyの発言すべて |
| `from:tilly plot` | Tillyの発言のうち、plotを含むもの |

検索の対象は、チェックを入れたチャンネルです。`/`キーを押すと検索欄に移動します。

## 設定

設定しなくても使えます。変えたいときは`settings.example.json`を`settings.json`という名前でコピーして編集してください。
`names`でチャンネルの名前を、`start_with`で最初に表示するチャンネルを決められます。リンクシェルは`ls1`～`ls8`、
クロスワールドリンクシェルは`cwls1`～`cwls8`です。履歴が見つからないときは、`folder`にChat 2のフォルダ、
`messenger_folder`にMessengerのログのフォルダを書いてください。詳しくは[英語版のREADME](README.md#settings)をご覧ください。

## プライバシー

- **何も送信しません。** アカウント登録も、アクセス解析も、外部への通信もありません。
- **ページを開けるのは自分のパソコンだけです。** ネットワークには公開されません。
- **履歴を書き換えません。** データベースはコピーを読むので、ゲームが使っているファイルを壊しません。
- **ゲームには触れません。** プラグインではなく、メッセージの送信もできません。

チャットにはほかの人の発言も含まれます。ログやスクリーンショットを公開するときは、相手に確認しましょう。

## ご意見

不具合やおかしな日本語を見つけたら、[Issue](https://github.com/malobear/pearldiver/issues)で教えてください。日本語でも大丈夫です。

Pearldiverは非公式のファン制作ツールです。Chat 2やXIV Messengerの開発者、Dalamud、XIVLauncher、Square Enixとは関係ありません。
FINAL FANTASYはSquare Enix Holdings Co., Ltd.の登録商標です。ライセンスは[MIT](LICENSE)です。
