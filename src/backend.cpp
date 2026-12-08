#include "backend.h"

#include <QCoreApplication>
#include <QDir>
#include <QEventLoopLocker>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>

Backend::Backend(QString helper, QObject *parent) : QObject(parent), helper_(std::move(helper)) {
    if (helper_.isEmpty()) {
        const QDir directory(QCoreApplication::applicationDirPath());
        helper_ = directory.filePath("camera_mcp.py");
        if (!QFileInfo::exists(helper_))
            helper_ = directory.filePath(QStringLiteral(OBSBOT_HELPER_DIR "/camera_mcp.py"));
    }
    connect(&process_, &QProcess::finished, this, &Backend::finished);
    connect(&process_, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            error_ = process_.errorString();
            locker_.reset();
            emit changed();
        }
    });
}

Backend::~Backend() = default;

void Backend::refresh() { call("camera_status"); }
void Backend::setSleeping(bool sleeping) { call("set_camera_sleep", {{"sleeping", sleeping}}); }
void Backend::setTrackingSpeed(const QString &speed) { call("set_tracking_speed", {{"speed", speed}}); }
void Backend::setControl(const QString &name, int value) {
    call("set_camera_control", {{"name", name}, {"value", value}});
}

void Backend::call(const QString &name, const QVariantMap &arguments) {
    if (busy())
        return;
    operation_ = name;
    error_.clear();
    locker_ = std::make_unique<QEventLoopLocker>();
    emit changed();
    const QJsonObject params{{"name", name}, {"arguments", QJsonObject::fromVariantMap(arguments)}};
    const QJsonObject request{{"jsonrpc", "2.0"}, {"id", 1}, {"method", "tools/call"}, {"params", params}};
    process_.start("python3", {helper_});
    process_.write(QJsonDocument(request).toJson(QJsonDocument::Compact) + '\n');
    process_.closeWriteChannel();
}

void Backend::finished(int exitCode) {
    const auto response = QJsonDocument::fromJson(process_.readAllStandardOutput()).object();
    const auto result = response.value("result").toObject();
    const auto message = result.value("content").toArray().at(0).toObject().value("text").toString();
    const auto data = QJsonDocument::fromJson(message.toUtf8()).object().toVariantMap();
    const QByteArray stderrOutput = process_.readAllStandardError();
    const QString operation = operation_;
    auto previousJob = std::move(locker_);
    if (exitCode || result.isEmpty() || result.value("isError").toBool() || data.isEmpty()) {
        error_ = message.isEmpty() ? QString::fromUtf8(stderrOutput).trimmed() : message;
        if (error_.isEmpty())
            error_ = tr("The camera helper returned an unreadable response.");
        if (operation == "camera_status" || operation == "list_camera_controls") {
            status_.clear();
            controls_.clear();
        }
    } else if (operation == "list_camera_controls") {
        updateControls(data);
    } else if (operation != "set_camera_control") {
        status_ = data;
    }
    if (error_.isEmpty() && (operation == "camera_status" || operation == "set_camera_control"))
        call("list_camera_controls");
    emit changed();
}

void Backend::updateControls(const QVariantMap &controls) {
    controls_.clear();
    for (auto it = controls.cbegin(); it != controls.cend(); ++it) {
        if (it.key() == "pan_speed" || it.key() == "tilt_speed" || it.key() == "zoom_continuous")
            continue;
        auto control = it.value().toMap();
        control.insert("name", it.key());
        controls_.append(control);
    }
}
