from flask import Flask, render_template, request, send_file, jsonify
import qrcode
from io import BytesIO
from PIL import Image, ImageOps  # 新增：处理图片和Logo

app = Flask(__name__)

# 颜色转换：#RRGGBB 转 RGB元组
def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

# 主页路由
@app.route('/')
def index():
    return render_template('index.html')

# 生成二维码的路由
@app.route('/generate', methods=['POST'])
def generate():
    try:
        # 获取基础参数
        data = request.form.get('data')
        if not data:
            return jsonify({'error': '请输入二维码数据！'}), 400

        # 解析颜色参数
        fore_color = hex_to_rgb(request.form.get('fore_color', '#000000'))
        back_color = hex_to_rgb(request.form.get('back_color', '#FFFFFF'))

        # 解析尺寸参数
        try:
            size = int(request.form.get('size', 300))
            size = max(100, min(800, size))  # 限制尺寸范围
        except ValueError:
            size = 300

        # 解析容错级别
        error_level_map = {
            'L': qrcode.constants.ERROR_CORRECT_L,
            'M': qrcode.constants.ERROR_CORRECT_M,
            'Q': qrcode.constants.ERROR_CORRECT_Q,
            'H': qrcode.constants.ERROR_CORRECT_H
        }
        error_level = error_level_map.get(
            request.form.get('error_level', 'M'),
            qrcode.constants.ERROR_CORRECT_M
        )

        # 生成基础二维码
        qr = qrcode.QRCode(
            error_correction=error_level,
            box_size=10,
            border=4
        )
        qr.add_data(data)
        qr.make(fit=True)

        # 创建二维码图片
        img = qr.make_image(fill_color=fore_color, back_color=back_color).convert('RGBA')

        # 调整尺寸
        img = img.resize((size, size), Image.LANCZOS)

        # 处理logo（如果有上传）
        logo_file = request.files.get('logo')
        if logo_file and logo_file.filename:
            try:
                # 打开logo图片
                logo = Image.open(logo_file.stream).convert('RGBA')
                
                # 计算logo尺寸（二维码的1/4大小）
                logo_size = int(size / 4)
                logo = logo.resize((logo_size, logo_size), Image.LANCZOS)

                # 给logo添加白色边框
                logo = ImageOps.expand(logo, border=2, fill=(255, 255, 255, 255))

                # 计算放置位置（居中）
                pos = ((size - logo_size) // 2, (size - logo_size) // 2)

                # 合并二维码和logo
                img.paste(logo, pos, logo)
            except Exception as e:
                return jsonify({'error': f'Logo处理失败: {str(e)}'}), 400

        # 保存到内存并返回
        img_io = BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)

        return send_file(img_io, mimetype='image/png')

    except Exception as e:
        return jsonify({'error': f'生成失败: {str(e)}'}), 500

# 适配Cloudflare Pages的启动配置
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)