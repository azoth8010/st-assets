# st-assets

多张 SillyTavern 角色卡共用的纯静态 WebP 素材与 SHA-256 清单仓库，主要用途：

- 为各角色卡提供 **jsDelivr 备份图源**（原主图床异常时自动降级）
- 为前端设置页的 **「一键离线缓存」** 提供 SHA-256 校验与增量更新源（零主图床额度消耗）

## 目录结构

```text
st-assets/
├── LICENSE                         # All Rights Reserved（禁止二传二改与商用）
├── README.md
├── .github/workflows/ci.yml        # 自动校验 manifest 字节数/SHA-256 与体积上限
├── scripts/
│   ├── build_manfan.py             # 从本地原图复现转码《迷宫饭》110 张 WebP
│   └── verify_manifest.py          # 校验所有卡片 manifest.json 与 45 MB 总预算
└── cards/
    └── manfan/
        ├── manifest.json           # schema=1，含每文件 bytes、sha256 与分组
        └── files/                  # 扁平存放 110 张 .webp（与图床 / 本地目录同名）
```

## 容量约定

- jsDelivr 对单个公开仓库有 **50 MB** 软上限，单文件上限 **20 MB**。
- 本仓 CI 将全部 `cards/` 总体积卡在 **45 MB** 以内；将来接近 **40 MB** 时新开 `st-assets-2` 分仓。

## 版权声明

详见 [LICENSE](./LICENSE)：仅允许配套角色卡运行时加载与玩家个人浏览器离线缓存，**禁止二传、二改或任何形式商业化**。同人作品原作版权归原作者与出版方所有。
