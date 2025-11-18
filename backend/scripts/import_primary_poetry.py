"""
批量导入部编人教版小学1-6年级古诗词
使用管理员账号导入为公共诗词
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Poetry, User, UserRole, GradeLevel
import uuid


def get_grade_level(grade_str: str) -> GradeLevel:
    """根据年级字符串返回学段枚举"""
    return GradeLevel.PRIMARY


def get_poetry_data():
    """返回所有诗词数据"""
    return [
        # 一年级上册
        {"grade": "一年级", "semester": "上册", "order": 1, "title": "咏鹅", "author": "骆宾王", "dynasty": "唐",
         "content": "鹅鹅鹅，曲项向天歌。\n白毛浮绿水，红掌拨清波。"},
        {"grade": "一年级", "semester": "上册", "order": 2, "title": "江南", "author": "汉乐府", "dynasty": "汉",
         "content": "江南可采莲，莲叶何田田。\n鱼戏莲叶间，鱼戏莲叶东，鱼戏莲叶西，鱼戏莲叶南，鱼戏莲叶北。"},
        {"grade": "一年级", "semester": "上册", "order": 3, "title": "画", "author": "王维", "dynasty": "唐",
         "content": "远看山有色，近听水无声。\n春去花还在，人来鸟不惊。"},
        {"grade": "一年级", "semester": "上册", "order": 4, "title": "悯农（其二）", "author": "李绅", "dynasty": "唐",
         "content": "锄禾日当午，汗滴禾下土。\n谁知盘中餐，粒粒皆辛苦。"},
        {"grade": "一年级", "semester": "上册", "order": 5, "title": "古朗月行（节选）", "author": "李白", "dynasty": "唐",
         "content": "小时不识月，呼作白玉盘。\n又疑瑶台镜，飞在青云端。"},
        {"grade": "一年级", "semester": "上册", "order": 6, "title": "风", "author": "李峤", "dynasty": "唐",
         "content": "解落三秋叶，能开二月花。\n过江千尺浪，入竹万竿斜。"},
        
        # 一年级下册
        {"grade": "一年级", "semester": "下册", "order": 7, "title": "春晓", "author": "孟浩然", "dynasty": "唐",
         "content": "春眠不觉晓，处处闻啼鸟。\n夜来风雨声，花落知多少。"},
        {"grade": "一年级", "semester": "下册", "order": 8, "title": "赠汪伦", "author": "李白", "dynasty": "唐",
         "content": "李白乘舟将欲行，忽闻岸上踏歌声。\n桃花潭水深千尺，不及汪伦送我情。"},
        {"grade": "一年级", "semester": "下册", "order": 9, "title": "静夜思", "author": "李白", "dynasty": "唐",
         "content": "床前明月光，疑是地上霜。\n举头望明月，低头思故乡。"},
        {"grade": "一年级", "semester": "下册", "order": 10, "title": "池上", "author": "白居易", "dynasty": "唐",
         "content": "小娃撑小艇，偷采白莲回。\n不解藏踪迹，浮萍一道开。"},
        {"grade": "一年级", "semester": "下册", "order": 11, "title": "小池", "author": "杨万里", "dynasty": "宋",
         "content": "泉眼无声惜细流，树阴照水爱晴柔。\n小荷才露尖尖角，早有蜻蜓立上头。"},
    ]


def get_more_poetry_data():
    """返回更多诗词数据（二年级到六年级）"""
    return [
        # 二年级上册
        {"grade": "二年级", "semester": "上册", "order": 12, "title": "登鹳雀楼", "author": "王之涣", "dynasty": "唐",
         "content": "白日依山尽，黄河入海流。\n欲穷千里目，更上一层楼。"},
        {"grade": "二年级", "semester": "上册", "order": 13, "title": "望庐山瀑布", "author": "李白", "dynasty": "唐",
         "content": "日照香炉生紫烟，遥看瀑布挂前川。\n飞流直下三千尺，疑是银河落九天。"},
        {"grade": "二年级", "semester": "上册", "order": 14, "title": "赠刘景文", "author": "苏轼", "dynasty": "宋",
         "content": "荷尽已无擎雨盖，菊残犹有傲霜枝。\n一年好景君须记，最是橙黄橘绿时。"},
        {"grade": "二年级", "semester": "上册", "order": 15, "title": "山行", "author": "杜牧", "dynasty": "唐",
         "content": "远上寒山石径斜，白云生处有人家。\n停车坐爱枫林晚，霜叶红于二月花。"},
        {"grade": "二年级", "semester": "上册", "order": 16, "title": "回乡偶书", "author": "贺知章", "dynasty": "唐",
         "content": "少小离家老大回，乡音无改鬓毛衰。\n儿童相见不相识，笑问客从何处来。"},
        {"grade": "二年级", "semester": "上册", "order": 18, "title": "敕勒歌", "author": "北朝民歌", "dynasty": "北朝",
         "content": "敕勒川，阴山下。\n天似穹庐，笼盖四野。\n天苍苍，野茫茫，风吹草低见牛羊。"},
        
        # 二年级下册
        {"grade": "二年级", "semester": "下册", "order": 19, "title": "村居", "author": "高鼎", "dynasty": "清",
         "content": "草长莺飞二月天，拂堤杨柳醉春烟。\n儿童散学归来早，忙趁东风放纸鸢。"},
        {"grade": "二年级", "semester": "下册", "order": 20, "title": "咏柳", "author": "贺知章", "dynasty": "唐",
         "content": "碧玉妆成一树高，万条垂下绿丝绦。\n不知细叶谁裁出，二月春风似剪刀。"},
        {"grade": "二年级", "semester": "下册", "order": 21, "title": "晓出净慈寺送林子方", "author": "杨万里", "dynasty": "宋",
         "content": "毕竟西湖六月中，风光不与四时同。\n接天莲叶无穷碧，映日荷花别样红。"},
        {"grade": "二年级", "semester": "下册", "order": 22, "title": "绝句", "author": "杜甫", "dynasty": "唐",
         "content": "两个黄鹂鸣翠柳，一行白鹭上青天。\n窗含西岭千秋雪，门泊东吴万里船。"},
        {"grade": "二年级", "semester": "下册", "order": 23, "title": "所见", "author": "袁枚", "dynasty": "清",
         "content": "牧童骑黄牛，歌声振林樾。\n意欲捕鸣蝉，忽然闭口立。"},
        {"grade": "二年级", "semester": "下册", "order": 24, "title": "悯农（其一）", "author": "李绅", "dynasty": "唐",
         "content": "春种一粒粟，秋收万颗子。\n四海无闲田，农夫犹饿死。"},
    ]


def get_all_poetry_data():
    """合并所有诗词数据"""
    all_data = get_poetry_data() + get_more_poetry_data()
    
    # 添加三到六年级的诗词（简化版，包含主要诗词）
    more_data = [
        # 三年级上册
        {"grade": "三年级", "semester": "上册", "order": 25, "title": "夜书所见", "author": "叶绍翁", "dynasty": "宋",
         "content": "萧萧梧叶送寒声，江上秋风动客情。\n知有儿童挑促织，夜深篱落一灯明。"},
        {"grade": "三年级", "semester": "上册", "order": 26, "title": "望天门山", "author": "李白", "dynasty": "唐",
         "content": "天门中断楚江开，碧水东流至此回。\n两岸青山相对出，孤帆一片日边来。"},
        {"grade": "三年级", "semester": "上册", "order": 27, "title": "饮湖上初晴后雨", "author": "苏轼", "dynasty": "宋",
         "content": "水光潋滟晴方好，山色空蒙雨亦奇。\n欲把西湖比西子，淡妆浓抹总相宜。"},
        
        # 三年级下册
        {"grade": "三年级", "semester": "下册", "order": 33, "title": "元日", "author": "王安石", "dynasty": "宋",
         "content": "爆竹声中一岁除，春风送暖入屠苏。\n千门万户曈曈日，总把新桃换旧符。"},
        {"grade": "三年级", "semester": "下册", "order": 34, "title": "清明", "author": "杜牧", "dynasty": "唐",
         "content": "清明时节雨纷纷，路上行人欲断魂。\n借问酒家何处有？牧童遥指杏花村。"},
        {"grade": "三年级", "semester": "下册", "order": 35, "title": "九月九日忆山东兄弟", "author": "王维", "dynasty": "唐",
         "content": "独在异乡为异客，每逢佳节倍思亲。\n遥知兄弟登高处，遍插茱萸少一人。"},
        
        # 四年级上册
        {"grade": "四年级", "semester": "上册", "order": 40, "title": "暮江吟", "author": "白居易", "dynasty": "唐",
         "content": "一道残阳铺水中，半江瑟瑟半江红。\n可怜九月初三夜，露似真珠月似弓。"},
        {"grade": "四年级", "semester": "上册", "order": 41, "title": "题西林壁", "author": "苏轼", "dynasty": "宋",
         "content": "横看成岭侧成峰，远近高低各不同。\n不识庐山真面目，只缘身在此山中。"},
        {"grade": "四年级", "semester": "上册", "order": 43, "title": "嫦娥", "author": "李商隐", "dynasty": "唐",
         "content": "云母屏风烛影深，长河渐落晓星沉。\n嫦娥应悔偷灵药，碧海青天夜夜心。"},
        
        # 四年级下册
        {"grade": "四年级", "semester": "下册", "order": 48, "title": "四时田园杂兴（其二十五）", "author": "范成大", "dynasty": "宋",
         "content": "昼出耘田夜绩麻，村庄儿女各当家。\n童孙未解供耕织，也傍桑阴学种瓜。"},
        {"grade": "四年级", "semester": "下册", "order": 50, "title": "清平乐·村居", "author": "辛弃疾", "dynasty": "宋",
         "content": "茅檐低小，溪上青青草。醉里吴音相媚好，白发谁家翁媪？\n大儿锄豆溪东，中儿正织鸡笼。最喜小儿亡赖，溪头卧剥莲蓬。"},
        
        # 五年级上册
        {"grade": "五年级", "semester": "上册", "order": 56, "title": "泊船瓜洲", "author": "王安石", "dynasty": "宋",
         "content": "京口瓜洲一水间，钟山只隔数重山。\n春风又绿江南岸，明月何时照我还？"},
        {"grade": "五年级", "semester": "上册", "order": 57, "title": "秋思", "author": "张籍", "dynasty": "唐",
         "content": "洛阳城里见秋风，欲作家书意万重。\n复恐匆匆说不尽，行人临发又开封。"},
        {"grade": "五年级", "semester": "上册", "order": 58, "title": "长相思", "author": "纳兰性德", "dynasty": "清",
         "content": "山一程，水一程，身向榆关那畔行，夜深千帐灯。\n风一更，雪一更，聒碎乡心梦不成，故园无此声。"},
        
        # 五年级下册
        {"grade": "五年级", "semester": "下册", "order": 63, "title": "牧童", "author": "吕岩", "dynasty": "唐",
         "content": "草铺横野六七里，笛弄晚风三四声。\n归来饱饭黄昏后，不脱蓑衣卧月明。"},
        {"grade": "五年级", "semester": "下册", "order": 64, "title": "舟过安仁", "author": "杨万里", "dynasty": "宋",
         "content": "一叶渔船两小童，收篙停棹坐船中。\n怪生无雨都张伞，不是遮头是使风。"},
        
        # 六年级上册
        {"grade": "六年级", "semester": "上册", "order": 71, "title": "六月二十七日望湖楼醉书", "author": "苏轼", "dynasty": "宋",
         "content": "黑云翻墨未遮山，白雨跳珠乱入船。\n卷地风来忽吹散，望湖楼下水如天。"},
        {"grade": "六年级", "semester": "上册", "order": 72, "title": "西江月·夜行黄沙道中", "author": "辛弃疾", "dynasty": "宋",
         "content": "明月别枝惊鹊，清风半夜鸣蝉。稻花香里说丰年，听取蛙声一片。\n七八个星天外，两三点雨山前。旧时茅店社林边，路转溪桥忽见。"},
        
        # 六年级下册
        {"grade": "六年级", "semester": "下册", "order": 79, "title": "春望", "author": "杜甫", "dynasty": "唐",
         "content": "国破山河在，城春草木深。感时花溅泪，恨别鸟惊心。\n烽火连三月，家书抵万金。白头搔更短，浑欲不胜簪。"},
        {"grade": "六年级", "semester": "下册", "order": 80, "title": "石灰吟", "author": "于谦", "dynasty": "明",
         "content": "千锤万凿出深山，烈火焚烧若等闲。\n粉骨碎身全不怕，要留清白在人间。"},
        {"grade": "六年级", "semester": "下册", "order": 81, "title": "竹石", "author": "郑燮", "dynasty": "清",
         "content": "咬定青山不放松，立根原在破岩中。\n千磨万击还坚劲，任尔东西南北风。"},
    ]
    
    return all_data + more_data



def import_poetry(admin_username: str = "admin"):
    """
    导入诗词数据
    
    Args:
        admin_username: 管理员用户名，默认为 "admin"
    """
    db = SessionLocal()
    
    try:
        # 查找管理员用户
        admin_user = db.query(User).filter(
            User.username == admin_username,
            User.role == UserRole.ADMIN
        ).first()
        
        if not admin_user:
            print(f"错误：未找到管理员用户 '{admin_username}'")
            print("请先创建管理员账号，或指定正确的管理员用户名")
            return
        
        print(f"使用管理员账号：{admin_user.username} (ID: {admin_user.id})")
        
        # 获取所有诗词数据
        POETRY_DATA = get_all_poetry_data()
        print(f"开始导入 {len(POETRY_DATA)} 首诗词...")
        
        imported_count = 0
        skipped_count = 0
        
        for idx, poetry_info in enumerate(POETRY_DATA, 1):
            # 检查是否已存在（根据标题和作者）
            existing = db.query(Poetry).filter(
                Poetry.title == poetry_info["title"],
                Poetry.author == poetry_info["author"],
                Poetry.is_public == True
            ).first()
            
            if existing:
                print(f"  [{idx}/{len(POETRY_DATA)}] 跳过（已存在）: {poetry_info['title']} - {poetry_info['author']}")
                skipped_count += 1
                continue
            
            # 创建诗词记录
            poetry = Poetry(
                id=uuid.uuid4(),
                title=poetry_info["title"],
                author=poetry_info["author"],
                dynasty=poetry_info.get("dynasty"),
                content=poetry_info["content"],
                translation=None,  # 可以后续补充
                annotation=None,   # 可以后续补充
                grade_level=get_grade_level(poetry_info["grade"]),
                textbook_version="部编人教版",
                semester=poetry_info["semester"],
                unit=f"第{poetry_info['order']}首",
                is_public=True,  # 标记为公共诗词
                user_id=admin_user.id
            )
            
            db.add(poetry)
            imported_count += 1
            
            print(f"  [{idx}/{len(POETRY_DATA)}] 导入: {poetry_info['grade']}{poetry_info['semester']} - {poetry_info['title']} ({poetry_info['author']})")
        
        # 提交事务
        db.commit()
        
        print("\n" + "="*60)
        print(f"导入完成！")
        print(f"  成功导入: {imported_count} 首")
        print(f"  跳过重复: {skipped_count} 首")
        print(f"  总计: {len(POETRY_DATA)} 首")
        print("="*60)
        
    except Exception as e:
        db.rollback()
        print(f"\n导入失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    # 可以通过命令行参数指定管理员用户名
    admin_username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    
    print("="*60)
    print("部编人教版小学1-6年级古诗词批量导入工具")
    print("="*60)
    print()
    
    import_poetry(admin_username)
