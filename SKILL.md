---
name: bilingual-video-dub
description: 双语换声。把单人讲话视频按实际口播方向从普通话配成英语或从英语配成普通话，保留原画面，输出带目标语字幕的 MP4 和可编辑 SRT。支持自己的音色和限时的微信客户试做。
---

# 双语换声

取得本地原片或用户指定的可访问视频。微信用文件原件。区分「本人作品」和「给同行免费试做」：后者默认最多 60 秒（包括结尾），原片较长时用对方选的片段，未指定时从起始处取不超过一分钟的完整句子；本人作品按要求处理全长。使用说话人同意的音色、服务和用途；单凭别人发过一个链接不能推定同意克隆。

## 首次使用

在独立的 Python 3 环境安装 requests、keyring，准备 FFmpeg（含 libass）、ffprobe 和本地 Whisper。优先复用已安装的可用工具；Apple Silicon 可用 mlx-whisper，其他机器可用 faster-whisper。需要下载模型时告知体积，以用户允许的方式安装。让学员自己在本机终端运行 scripts/voice.py setup，用无回显输入保存到操作系统密钥库；也可继承 MINIMAX_API_KEY。避免把 key 写进会话、脚本、课程、版本库或日志。运行 scripts/voice.py check 只读验证。国际平台默认 api.minimax.io；中国平台 key 仅用于对应的官方域名。

## 每次操作

1. 用 ffprobe 检查音视频轨和时长，抽听首中尾有人讲话的片段，用本地 Whisper 自动识别（transcribe，不指定语言、不调用翻译模式）。按有效讲话时长决定主要语言。普通话 → 英语；英语 → 普通话。楼盘英文名不改变方向。无讲话、其他主要语种、多人归属不清或两种语言势均力敌时询问用户。使用 faster-whisper 时运行 scripts/listen.py 原片.mp4 source.json，微信试做加 --wechat-trial，可用 --start 选起点。source.json 的秒数从所选片段开始；渲染也用同一起点和上限。按最终时间窗口逐段转写，保留起止秒数。
2. 按镜头翻译成目标语言的自然口语。回对口播和画面中的面积、价格、单位、专名、比较范围和主观语气。如帖子描述和画面矛盾，标出区别。分别写字幕和适合朗读的数字，避免把参考语音中的口音当作本人讲目标语言的真实表现。
3. 用已有本人音色时只读传入已确认的 voice_id。新建客户音色前确认对方同意将本条必要的清晰人声片段送 MiniMax，用于此次配音；提取至少 10 秒、少音乐和回声的同一人 WAV，按官方限制处理；素材不足请对方补录。可用对方实际讲目标语言的参考音频改善试听。向用户说明可能按音色和合成量计费，已同意的本次操作可直接执行。每单建独立工作目录，在目录内运行 voice.py clone reference.wav。保留创建回执到交付结束。新建本人长期音色走服务商的个人音色管理，勿使用临时客户命令。
4. 先做一句或 10–15 秒试听，确认专名、节奏和声线。需要客户确认时等用户转来反馈。写 target.txt，运行 voice.py speak zh target.txt clip.mp3 或 speak en target.txt clip.mp3（本人已有音色加 --voice ID）。每段一个文件，失败恢复时只补缺段。超过镜头时间先缩短译句，然后合成；轻度 atempo 可微调，无须改变画面播放速度。临时音色的清理不会影响已生成的 MP4。
5. 在原片时间轴上按秒放置对白，避免叠句，按原视频时长补足尾部。有可用的独立背景轨就保留，只有混合声轨可分离或静音原对白，实听避免双语重叠。字幕按自然短句断行，保持数字、英文词完整；在 FFmpeg/libass 或等效工具中明确指定本机含目标文字的字体，按原画幅检查脸、原字卡和底部安全区。保留原镜头、口型和方向，导出 H.264/AAC MP4 与 UTF-8 SRT。
6. 复核导出的文件：可完整解码，音轨为目标语；对照时间码和原数字，抽看开头、中间、结尾字形；试听音量、读音、口音和结尾。交付文件路径。微信客户试做回给原会话，由用户决定发送，可附免费课邀请。未获授权不代发或公开客户素材。
7. 本次客户成片已交付并确认用完后，在同一单工作目录执行 voice.py finish。它只清除此单随机生成、创建前不存在、回执匹配的临时 ID，随后核对账户其他音色与受保护音色。既有音色和本人音色永久排除；不按名字相似、列表顺序或占用量挑选。没有可靠回执时报告，勿猜测或循环删除。

MiniMax 接口参考：[开通与密钥](https://platform.minimax.io/docs/guides/quickstart-preparation)、[克隆](https://platform.minimax.io/docs/api-reference/voice-cloning-clone)、[语音合成](https://platform.minimax.io/docs/api-reference/speech-t2a-http)、[音色管理](https://platform.minimax.io/docs/api-reference/voice-management-delete)。
