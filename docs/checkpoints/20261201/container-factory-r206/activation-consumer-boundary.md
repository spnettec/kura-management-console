# R206 首次消费者与产品启动边界

R206 创建与冷启的实际 SCR 原件均为 SATISFIED、消费者为空，随后由 test.r206.container-factory 首次 getService 激活并完成实际 HTTP 业务。这两项行为已验收。当前原件没有覆盖 enabled 实例在无额外测试消费者时的产品启动和冷启，不能用探针触发替代该条件。

Core 当前 e15d27c 的绑定方法只使用 ServiceReference 登记元数据，本路径没有获取目标服务对象。Container 当前 d4935dc 的 DS 声明没有 immediate，且只提供 ConfigurableComponent。这些源事实用于定位下一条需要实际核证的产品路径，不作其他产品调用者不存在的全局结论。

Core 方法

```java
    protected void addConfigurableComponent(final ServiceReference<ConfigurableComponent> reference) {
        final String servicePid = getServicePid(reference);
        if (servicePid == null) {
            return;
        }
        final String kuraPid = makeString(reference.getProperty(ConfigurationService.KURA_SERVICE_PID));
        final String factoryPid = makeString(reference.getProperty(ConfigurationAdmin.SERVICE_FACTORYPID));
        registerComponentConfiguration(kuraPid, servicePid, factoryPid);
    }
```

Container 描述符仍为本轮实际包内的 containerinstance.xml。后续先从正式产品入口核对 enabled 创建与冷启是否需要显式生命周期消费者；若存在产品缺陷，先留实际状态，再修复并经正式包验证。R206 已通过的首次消费者和业务场景不重放。

源文件 SHA-256

- kura/kura/org.eclipse.kura.core.configuration/src/main/java/org/eclipse/kura/core/configuration/ConfigurationServiceImpl.java 19dcd4920df36b7400702f0138dd4798263680042b1801399e93bbce68989859
- kura-container/bundles/org.eclipse.kura.container.provider/OSGI-INF/containerinstance.xml e84d06c0aaccf10a5187558fc41ede72d4ec3c22cbe239376f9547c487349738
