import SwiftUI

// MARK: - Cron Jobs View

struct CronView: View {
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var showDisabled = true
    
    var jobs: [GatewayCronJob] {
        let all = gatewayManager.allCronJobs
        return showDisabled ? all : all.filter { $0.enabled }
    }
    
    var body: some View {
        VStack(spacing: 0) {
            Toggle("Show Disabled", isOn: $showDisabled)
                .padding(.horizontal)
                .padding(.vertical, 8)
            
            List {
                ForEach(jobs) { job in
                    CronJobRow(job: job)
                        .swipeActions(edge: .trailing) {
                            Button("Run Now") {
                                runJob(job)
                            }
                            .tint(.blue)
                        }
                }
            }
            .listStyle(.plain)
        }
        .navigationTitle("Cron Jobs (\(jobs.count))")
        .refreshable {
            await refreshCron()
        }
    }
    
    private func runJob(_ job: GatewayCronJob) {
        guard let gw = gatewayManager.gateway(for: job.gatewayId) else { return }
        Task { try? await gw.runCron(jobId: job.jobId) }
    }
    
    private func refreshCron() async {
        await withTaskGroup(of: Void.self) { group in
            for gw in gatewayManager.gateways where gw.status == .paired {
                group.addTask { let _ = try? await gw.listCron() }
            }
        }
    }
}

struct CronJobRow: View {
    let job: GatewayCronJob
    
    var body: some View {
        HStack(spacing: 12) {
            Text(job.statusEmoji)
                .font(.title3)
            
            VStack(alignment: .leading, spacing: 2) {
                HStack {
                    Text(job.name)
                        .font(.subheadline.bold())
                        .lineLimit(1)
                    if !job.enabled {
                        Text("DISABLED")
                            .font(.caption2)
                            .foregroundColor(.orange)
                            .padding(.horizontal, 4)
                            .padding(.vertical, 1)
                            .background(Color.orange.opacity(0.15))
                            .cornerRadius(3)
                    }
                }
                
                HStack(spacing: 8) {
                    Text(job.schedule)
                        .font(.caption.monospaced())
                        .foregroundColor(.secondary)
                    Text("→")
                        .font(.caption)
                        .foregroundColor(.secondary)
                    Text(job.sessionTarget)
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }
            
            Spacer()
            
            VStack(alignment: .trailing, spacing: 2) {
                Text(job.gatewayName)
                    .font(.caption2)
                    .padding(.horizontal, 6)
                    .padding(.vertical, 2)
                    .background(Color(.systemGray5))
                    .cornerRadius(4)
                
                Text(job.nextRunTimeAgo)
                    .font(.caption2)
                    .foregroundColor(.secondary)
                
                if job.consecutiveErrors > 0 {
                    Text("\(job.consecutiveErrors) errors")
                        .font(.caption2)
                        .foregroundColor(.red)
                }
            }
        }
        .padding(.vertical, 4)
        .opacity(job.enabled ? 1.0 : 0.5)
    }
}
