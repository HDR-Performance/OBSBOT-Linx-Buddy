#pragma once

#include <QObject>
#include <QProcess>
#include <QVariantList>
#include <QVariantMap>
#include <memory>

class QEventLoopLocker;

class Backend : public QObject {
    Q_OBJECT
    Q_PROPERTY(bool busy READ busy NOTIFY changed)
    Q_PROPERTY(QVariantMap status READ status NOTIFY changed)
    Q_PROPERTY(QVariantList controls READ controls NOTIFY changed)
    Q_PROPERTY(QString error READ error NOTIFY changed)

public:
    explicit Backend(QString helper = {}, QObject *parent = nullptr);
    ~Backend() override;

    bool busy() const { return locker_ != nullptr; }
    QVariantMap status() const { return status_; }
    QVariantList controls() const { return controls_; }
    QString error() const { return error_; }

    Q_INVOKABLE void refresh();
    Q_INVOKABLE void setSleeping(bool sleeping);
    Q_INVOKABLE void setTrackingSpeed(const QString &speed);
    Q_INVOKABLE void setControl(const QString &name, int value);

signals:
    void changed();

private:
    void call(const QString &name, const QVariantMap &arguments = {});
    void finished(int exitCode);
    void updateControls(const QVariantMap &controls);

    QProcess process_;
    QString helper_;
    QString operation_;
    QString error_;
    QVariantMap status_;
    QVariantList controls_;
    std::unique_ptr<QEventLoopLocker> locker_;
};
