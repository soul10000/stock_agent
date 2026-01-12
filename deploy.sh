#!/bin/bash
# ==============================================================================
# AI Stock Agent - 一键部署脚本
# 支持系统: Ubuntu 20.04+, Debian 11+, CentOS 8+, Alibaba Cloud Linux
# ==============================================================================

set -e  # 遇到错误立即退出

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 打印横幅
print_banner() {
    echo -e "${BLUE}"
    echo "=============================================="
    echo "   AI Stock Agent - 一键部署脚本"
    echo "=============================================="
    echo -e "${NC}"
}

# 检查是否为 root 用户
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "请使用 root 用户或 sudo 运行此脚本"
        exit 1
    fi
}

# 检测系统类型
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$ID
        OS_VERSION=$VERSION_ID
    elif [ -f /etc/redhat-release ]; then
        OS="centos"
    else
        log_error "无法检测系统类型"
        exit 1
    fi
    log_info "检测到系统: $OS $OS_VERSION"
}

# 安装 Docker
install_docker() {
    log_info "检查 Docker 安装状态..."

    if command -v docker &> /dev/null; then
        DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
        log_success "Docker 已安装: $DOCKER_VERSION"
    else
        log_info "开始安装 Docker..."

        if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
            apt-get update
            apt-get install -y ca-certificates curl gnupg lsb-release
            install -m 0755 -d /etc/apt/keyrings
            curl -fsSL https://download.docker.com/linux/$OS/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
            chmod a+r /etc/apt/keyrings/docker.gpg
            echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/$OS $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
            apt-get update
            apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
        elif [ "$OS" = "centos" ] || [ "$OS" = "almalinux" ] || [ "$OS" = "rhel" ]; then
            yum install -y yum-utils
            yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
            yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
        elif [ "$OS" = "alinux" ]; then
            yum install -y docker docker-compose
        else
            log_error "不支持的系统: $OS"
            exit 1
        fi

        # 启动 Docker
        systemctl start docker
        systemctl enable docker

        log_success "Docker 安装完成"
    fi

    # 安装 docker-compose（如果不存在）
    if ! command -v docker-compose &> /dev/null; then
        log_info "安装 docker-compose..."
        curl -SL https://github.com/docker/compose/releases/download/v2.23.0/docker-compose-linux-x86_64 -o /usr/local/bin/docker-compose
        chmod +x /usr/local/bin/docker-compose
        log_success "docker-compose 安装完成"
    fi
}

# 配置防火墙
configure_firewall() {
    log_info "配置防火墙..."

    if command -v ufw &> /dev/null; then
        # Ubuntu/Debian 使用 ufw
        ufw allow 80/tcp
        ufw allow 443/tcp
        ufw allow 8000/tcp
        ufw allow 8501/tcp
        log_success "UFW 防火墙规则已添加"
    elif command -v firewall-cmd &> /dev/null; then
        # CentOS/RHEL 使用 firewalld
        firewall-cmd --permanent --add-port=80/tcp
        firewall-cmd --permanent --add-port=443/tcp
        firewall-cmd --permanent --add-port=8000/tcp
        firewall-cmd --permanent --add-port=8501/tcp
        firewall-cmd --reload
        log_success "Firewalld 防火墙规则已添加"
    else
        log_warning "未检测到防火墙，请手动开放端口: 80, 443, 8000, 8501"
    fi
}

# 配置环境变量
configure_env() {
    log_info "配置环境变量..."

    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            cp .env.example .env
            log_info "已创建 .env 文件（从 .env.example 复制）"
            log_warning "请编辑 .env 文件，填入你的 API 密钥和配置"
        else
            log_error ".env.example 文件不存在"
        fi
    else
        log_info ".env 文件已存在"
    fi
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    mkdir -p data uploads logs nginx/ssl nginx/logs
    chmod -R 755 data uploads logs nginx/logs
    log_success "目录创建完成"
}

# 启动服务
start_services() {
    log_info "构建并启动服务..."

    # 构建镜像
    docker-compose build --no-cache

    # 启动服务
    docker-compose up -d

    # 等待服务启动
    log_info "等待服务启动..."
    sleep 10

    # 检查服务状态
    docker-compose ps

    log_success "服务启动完成"
}

# 显示服务信息
show_info() {
    echo ""
    echo -e "${GREEN}==============================================${NC}"
    echo -e "${GREEN}   部署完成！${NC}"
    echo -e "${GREEN}==============================================${NC}"
    echo ""
    echo -e "${BLUE}服务访问地址:${NC}"
    echo -e "  • 前端界面: ${GREEN}http://$(hostname -I | awk '{print $1}')${NC}"
    echo -e "  • 后端API:  ${GREEN}http://$(hostname -I | awk '{print $1}'):8000${NC}"
    echo -e "  • API文档:  ${GREEN}http://$(hostname -I | awk '{print $1}'):8000/docs${NC}"
    echo ""
    echo -e "${BLUE}常用命令:${NC}"
    echo -e "  • 查看日志: ${YELLOW}docker-compose logs -f${NC}"
    echo -e "  • 停止服务: ${YELLOW}docker-compose down${NC}"
    echo -e "  • 重启服务: ${YELLOW}docker-compose restart${NC}"
    echo -e "  • 查看状态: ${YELLOW}docker-compose ps${NC}"
    echo ""
    echo -e "${BLUE}如果使用域名访问，请:${NC}"
    echo -e "  1. 将域名 A 记录指向服务器 IP"
    echo -e "  2. 编辑 nginx/conf.d/ai-stock.conf，修改 server_name"
    echo -e "  3. 重启 nginx: ${YELLOW}docker-compose restart nginx${NC}"
    echo ""
    echo -e "${BLUE}配置 SSL 证书 (HTTPS):${NC}"
    echo -e "  1. 安装 certbot: ${YELLOW}apt-get install certbot${NC}"
    echo -e "  2. 获取证书: ${YELLOW}certbot certonly --standalone -d your-domain.com${NC}"
    echo -e "  3. 将证书复制到 nginx/ssl/ 目录"
    echo -e "  4. 启用 nginx 配置中的 HTTPS 部分"
    echo ""
}

# 主函数
main() {
    print_banner

    # 检查运行环境
    check_root

    # 检测系统
    detect_os

    # 安装 Docker
    install_docker

    # 配置防火墙
    configure_firewall

    # 创建目录
    create_directories

    # 配置环境变量
    configure_env

    # 启动服务
    start_services

    # 显示信息
    show_info

    log_success "部署完成！"
}

# 运行主函数
main "$@"
