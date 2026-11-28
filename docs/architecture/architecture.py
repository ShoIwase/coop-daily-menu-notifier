"""README の構成図を生成する。

AWS 公式アイコンや各サービスのアイコンを同梱した `diagrams` ライブラリを使う。
graphviz が必要（macOS: `brew install graphviz`）。

    python3 -m venv /tmp/diagrams && /tmp/diagrams/bin/pip install diagrams
    /tmp/diagrams/bin/python docs/architecture/architecture.py

出力: docs/architecture/architecture.png
"""

from pathlib import Path

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.general import InternetAlt1
from diagrams.aws.ml import Bedrock
from diagrams.aws.security import IAMRole
from diagrams.onprem.ci import GithubActions
from diagrams.onprem.compute import Server
from diagrams.onprem.vcs import Github
from diagrams.programming.language import Typescript
from diagrams.saas.chat import Discord

FONT = "Hiragino Sans"
OUT = Path(__file__).with_name("architecture")

graph_attr = {
    "fontname": FONT,
    "fontsize": "22",
    "pad": "0.4",
    "nodesep": "0.8",
    "ranksep": "0.8",
    "splines": "spline",
    "bgcolor": "white",
}
node_attr = {"fontname": FONT, "fontsize": "13"}
edge_attr = {"fontname": FONT, "fontsize": "11"}
cluster_attr = {"fontname": FONT, "fontsize": "15", "margin": "16"}


def same_rank(cluster, *nodes):
    """クラスタ内のノードを横一列に並べる（dot はクラスタ自体の rank=same を無視するため）。"""
    ids = "; ".join(f'"{n._id}"' for n in nodes)
    cluster.dot.body.append(f"{{rank=same; {ids}}}")


# 色覚に頼らないよう、線は色を変えずラベルと線種で区別する
# 実線: 献立データの流れ / 点線: 別リポジトリ（home/iot）側の処理
other_repo = {"style": "dashed"}

with Diagram(
    "coop-daily-menu-notifier",
    filename=str(OUT),
    outformat="png",
    show=False,
    direction="TB",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    coop = InternetAlt1("コープデリ eフレンズ\n献立カレンダー PDF")

    with Cluster("GitHub Actions（月〜水 12:17 JST）", graph_attr=cluster_attr) as runner:
        login = Typescript("Playwright\nログインして\nPDF の URL を探す")
        crop = Typescript("poppler\nコースの表だけを\n画像に切り出す")
        shape = Typescript("曜日別の\n献立リストに整形")
        same_rank(runner, login, crop, shape)

    with Cluster("AWS（ap-northeast-1）", graph_attr=cluster_attr) as aws:
        role = IAMRole("IAM ロール\nOIDC で引き受け")
        bedrock = Bedrock("Bedrock\nClaude Haiku 4.5\n画像を読み取る")
        same_rank(aws, role, bedrock)

    with Cluster("このリポジトリ", graph_attr=cluster_attr) as repo_cluster:
        repo = Github("data/menu-cache.json\n今週と来週の 2 週分")

    gha = GithubActions("schedule\n来週分が無いときだけ取得")

    with Cluster("自宅サーバー（home リポジトリ）", graph_attr=cluster_attr) as home:
        iot = Server("home/iot\n毎朝 7 時のレポート")

    discord = Discord("Discord\n家族用")

    # 取得と整形
    gha >> login
    login >> Edge(label="ログイン・PDF 取得") >> coop
    login >> crop >> shape
    shape >> Edge(label="OIDC") >> role >> bedrock
    shape >> Edge(label="コミット") >> repo

    # 使う側（home/iot）
    repo >> Edge(label="raw URL で読む", **other_repo) >> iot
    iot >> Edge(label="平日の当日分", **other_repo) >> discord
